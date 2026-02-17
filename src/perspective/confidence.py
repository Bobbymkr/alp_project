"""
Statistical Confidence Calculator

This module calculates confidence scores for perspective classifications
using purely statistical methods - no LLM judgment involved.

Confidence Formula:
    confidence = (
        vector_similarity * 0.25 +
        source_authority * 0.30 +
        extraction_quality * 0.25 +
        perspective_clarity * 0.20
    )

Components:
- vector_similarity: Retrieval similarity score (0.0-1.0)
- source_authority: Pre-computed based on venue/channel reputation
- extraction_quality: Vision/audio extraction confidence
- perspective_clarity: How clear the pro/con classification is
"""

import logging
from dataclasses import dataclass, field
from statistics import harmonic_mean
from typing import Any, Dict, List, Optional

from src.perspective.models import (
    PerspectiveMetadata,
    SourceAuthority,
    SourceType,
)


@dataclass
class ConfidenceWeights:
    """
    Configurable weights for confidence calculation.

    Default weights based on importance:
    - source_authority (0.30): Most important - source quality
    - vector_similarity (0.25): Retrieval relevance
    - extraction_quality (0.25): Content extraction confidence
    - perspective_clarity (0.20): Classification clarity
    """

    vector_similarity: float = 0.25
    source_authority: float = 0.30
    extraction_quality: float = 0.25
    perspective_clarity: float = 0.20

    def __post_init__(self):
        """Validate weights sum to 1.0."""
        total = (
            self.vector_similarity
            + self.source_authority
            + self.extraction_quality
            + self.perspective_clarity
        )
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"Weights must sum to 1.0, got {total}")

    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "vector_similarity": self.vector_similarity,
            "source_authority": self.source_authority,
            "extraction_quality": self.extraction_quality,
            "perspective_clarity": self.perspective_clarity,
        }


@dataclass
class ConfidenceBreakdown:
    """
    Detailed breakdown of confidence score components.

    Provides transparency into how the final score was calculated.
    """

    vector_similarity: float
    source_authority: float
    extraction_quality: float
    perspective_clarity: float
    final_score: float
    weights: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "components": {
                "vector_similarity": self.vector_similarity,
                "source_authority": self.source_authority,
                "extraction_quality": self.extraction_quality,
                "perspective_clarity": self.perspective_clarity,
            },
            "weights": self.weights,
            "final_score": self.final_score,
        }


class ConfidenceCalculator:
    """
    Purely statistical confidence calculator.

    No LLM judgment involved - all scores are computed from
    measurable factors like source quality, retrieval similarity,
    and extraction metrics.

    Usage:
        calculator = ConfidenceCalculator(config)

        # Single chunk confidence
        confidence = calculator.calculate(
            vector_similarity=0.85,
            source_type="arxiv",
            extraction_quality=0.90,
            perspective_clarity=0.80,
        )

        # Get detailed breakdown
        breakdown = calculator.calculate_breakdown(
            vector_similarity=0.85,
            source_type="arxiv",
            extraction_quality=0.90,
            perspective_clarity=0.80,
        )
    """

    DEFAULT_EXTRACTION_QUALITY = {
        SourceType.ARXIV.value: 0.85,
        SourceType.PDF.value: 0.80,
        SourceType.PDF_ACADEMIC.value: 0.85,
        SourceType.YOUTUBE.value: 0.70,
        SourceType.YOUTUBE_VERIFIED.value: 0.75,
        SourceType.WEB.value: 0.65,
        SourceType.CODE.value: 0.75,
        SourceType.AUDIO.value: 0.65,
        SourceType.VIDEO.value: 0.65,
        SourceType.UNKNOWN.value: 0.50,
    }

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize confidence calculator.

        Args:
            config: Configuration dictionary with optional weight overrides
            logger: Logger instance
        """
        self.config = config or {}
        self.logger = logger or logging.getLogger(__name__)

        perspective_config = self.config.get("perspectives", {})
        confidence_config = perspective_config.get("confidence", {})

        self.weights = ConfidenceWeights(
            vector_similarity=confidence_config.get("weight_vector_similarity", 0.25),
            source_authority=confidence_config.get("weight_source_authority", 0.30),
            extraction_quality=confidence_config.get("weight_extraction_quality", 0.25),
            perspective_clarity=confidence_config.get(
                "weight_perspective_clarity", 0.20
            ),
        )

        authority_config = perspective_config.get("source_authority", {})
        self.custom_authority_scores = authority_config

        self.logger.info(
            f"ConfidenceCalculator initialized with weights: {self.weights.to_dict()}"
        )

    def calculate(
        self,
        vector_similarity: float,
        source_type: str,
        extraction_quality: Optional[float] = None,
        perspective_clarity: float = 0.5,
        citation_count: int = 0,
        is_verified: bool = False,
        is_educational: bool = False,
        publisher_type: Optional[str] = None,
    ) -> float:
        """
        Calculate composite confidence score.

        Args:
            vector_similarity: Retrieval similarity score (0.0-1.0)
            source_type: Type of source (arxiv, youtube, pdf, etc.)
            extraction_quality: Quality of text extraction (0.0-1.0)
            perspective_clarity: How clear the classification is (0.0-1.0)
            citation_count: Number of citations (for academic sources)
            is_verified: Whether source/creator is verified
            is_educational: Whether content is educational
            publisher_type: Type of publisher

        Returns:
            Confidence score between 0.0 and 1.0
        """
        source_authority = self._get_source_authority(
            source_type,
            citation_count=citation_count,
            is_verified=is_verified,
            is_educational=is_educational,
            publisher_type=publisher_type,
        )

        if extraction_quality is None:
            extraction_quality = self.DEFAULT_EXTRACTION_QUALITY.get(source_type, 0.50)

        vector_sim = self._clamp(vector_similarity)
        ext_quality = self._clamp(extraction_quality)
        persp_clarity = self._clamp(perspective_clarity)

        confidence = (
            vector_sim * self.weights.vector_similarity
            + source_authority * self.weights.source_authority
            + ext_quality * self.weights.extraction_quality
            + persp_clarity * self.weights.perspective_clarity
        )

        return self._clamp(confidence)

    def calculate_breakdown(
        self,
        vector_similarity: float,
        source_type: str,
        extraction_quality: Optional[float] = None,
        perspective_clarity: float = 0.5,
        **kwargs,
    ) -> ConfidenceBreakdown:
        """
        Calculate confidence with detailed breakdown.

        Returns breakdown showing each component's contribution
        to the final score for transparency.

        Args:
            Same as calculate()

        Returns:
            ConfidenceBreakdown with component scores and final score
        """
        source_authority = self._get_source_authority(source_type, **kwargs)

        if extraction_quality is None:
            extraction_quality = self.DEFAULT_EXTRACTION_QUALITY.get(source_type, 0.50)

        vector_sim = self._clamp(vector_similarity)
        ext_quality = self._clamp(extraction_quality)
        persp_clarity = self._clamp(perspective_clarity)

        final_score = self.calculate(
            vector_similarity=vector_similarity,
            source_type=source_type,
            extraction_quality=extraction_quality,
            perspective_clarity=perspective_clarity,
            **kwargs,
        )

        return ConfidenceBreakdown(
            vector_similarity=vector_sim,
            source_authority=source_authority,
            extraction_quality=ext_quality,
            perspective_clarity=persp_clarity,
            final_score=final_score,
            weights=self.weights.to_dict(),
        )

    def calculate_from_metadata(
        self,
        metadata: Dict[str, Any],
        vector_similarity: float = 0.5,
    ) -> float:
        """
        Calculate confidence from existing metadata.

        Args:
            metadata: Chunk metadata dictionary
            vector_similarity: Retrieval similarity

        Returns:
            Confidence score
        """
        source_type = metadata.get("source_type", "unknown")
        extraction_quality = metadata.get("extraction_quality")
        perspective_clarity = metadata.get("confidence_extraction", 0.5)

        citation_count = metadata.get("citation_count", 0)
        is_verified = metadata.get("channel_verified", False)
        is_educational = metadata.get("is_educational", False)
        publisher_type = metadata.get("publisher_type")

        return self.calculate(
            vector_similarity=vector_similarity,
            source_type=source_type,
            extraction_quality=extraction_quality,
            perspective_clarity=perspective_clarity,
            citation_count=citation_count,
            is_verified=is_verified,
            is_educational=is_educational,
            publisher_type=publisher_type,
        )

    def calculate_perspective_strength(
        self,
        chunks: List[Dict[str, Any]],
    ) -> Dict[str, float]:
        """
        Calculate aggregate strength for each perspective.

        Uses harmonic mean to penalize low-confidence chunks.

        Args:
            chunks: List of chunk dictionaries with 'perspective_type'
                    and confidence-related metadata

        Returns:
            Dictionary of perspective -> strength score
        """
        by_perspective: Dict[str, List[float]] = {}

        for chunk in chunks:
            metadata = chunk.get("metadata", chunk)
            perspective = metadata.get("perspective_type", "neutral")

            vector_sim = chunk.get("similarity", 0.5)
            confidence = self.calculate_from_metadata(metadata, vector_sim)

            if perspective not in by_perspective:
                by_perspective[perspective] = []
            by_perspective[perspective].append(confidence)

        strengths = {}
        for perspective, scores in by_perspective.items():
            if scores:
                strengths[perspective] = harmonic_mean(scores)
            else:
                strengths[perspective] = 0.0

        return strengths

    def _get_source_authority(
        self,
        source_type: str,
        citation_count: int = 0,
        is_verified: bool = False,
        is_educational: bool = False,
        publisher_type: Optional[str] = None,
    ) -> float:
        """
        Get source authority score.

        Uses SourceAuthority scoring with optional custom overrides
        from configuration.
        """
        custom_score = self.custom_authority_scores.get(source_type)
        if custom_score is not None:
            return float(custom_score)

        return SourceAuthority.score(
            source_type=source_type,
            citation_count=citation_count,
            is_verified=is_verified,
            is_educational=is_educational,
            publisher_type=publisher_type,
        )

    def _clamp(self, value: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
        """Clamp value to range."""
        return max(min_val, min(max_val, value))

    def get_quality_threshold(self, level: str = "medium") -> float:
        """
        Get confidence threshold for quality level.

        Args:
            level: One of 'low', 'medium', 'high'

        Returns:
            Threshold value
        """
        thresholds = {
            "low": 0.4,
            "medium": 0.6,
            "high": 0.8,
        }
        return thresholds.get(level, 0.6)

    def classify_confidence(self, score: float) -> str:
        """
        Classify confidence score into level.

        Args:
            score: Confidence score (0.0-1.0)

        Returns:
            Level string: 'low', 'medium', or 'high'
        """
        if score >= 0.8:
            return "high"
        elif score >= 0.6:
            return "medium"
        else:
            return "low"


def create_confidence_calculator(
    config: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None,
) -> ConfidenceCalculator:
    """
    Factory function to create ConfidenceCalculator.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        ConfidenceCalculator instance
    """
    return ConfidenceCalculator(config, logger)
