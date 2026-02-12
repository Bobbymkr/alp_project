"""
Base Vision Loader Module for ALP
Version: 1.0
Description: Abstract base class and shared dataclasses for vision document loaders

Defines strict interface contracts that all vision loaders must implement.
Provides standard output format for compatibility across ALP system.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple, Optional, List, Dict


@dataclass
class VisionResult:
    """
    Standard output from any vision document loader.

    Provides consistent structure for:
    - Extracted text content
    - Quality metrics (confidence)
    - Processing metadata
    - Warnings/errors encountered during extraction
    """

    text: str
    confidence: float
    pages_processed: int
    warnings: List[str]
    metadata: dict

    def to_dict(self) -> dict:
        """
        Convert to dictionary for IngestionPipeline compatibility.
        """
        return {
            "text": self.text,
            "confidence": self.confidence,
            "pages_processed": self.pages_processed,
            "warnings": self.warnings,
            "metadata": self.metadata,
        }

    def to_markdown(self) -> str:
        """
        Generate markdown with quality metadata.
        Useful for debugging and logging.
        """
        lines = [
            "# Vision Extraction Result",
            "",
            f"**Confidence:** {self.confidence:.2%}",
            f"**Pages Processed:** {self.pages_processed}",
            f"**Loader:** {self.metadata.get('loader', 'unknown')}",
            "",
            "## Extracted Text",
            "",
            f"{self.text}",
        ]

        if self.warnings:
            lines.extend(["", f"## Warnings ({len(self.warnings)})"])
            for warning in self.warnings:
                lines.append(f"- {warning}")

        return "\n".join(lines)


@dataclass
class ExtractionQuality:
    """
    Quality metrics for document extraction operations.

    Tracks both quantitative metrics and qualitative warnings.
    """

    total_pages: int
    pages_with_content: int
    confidence_score: float
    warnings: List[str]

    def calculate_confidence(self) -> float:
        """
        Calculate normalized confidence score.
        """
        if self.total_pages == 0:
            return 0.0

        content_ratio = self.pages_with_content / self.total_pages
        return content_ratio * self.confidence_score


class BaseVisionLoader(ABC):
    """
    Abstract base class for vision document loaders.

    Defines interface contract that all vision loaders must implement.
    """

    @abstractmethod
    def load_document(self, file_path: str) -> VisionResult:
        """
        Load and process a document, returning structured result.

        Args:
            file_path: Path to document file (PDF, image, etc.)

        Returns:
            VisionResult with extracted text and metadata

        Raises:
            FileNotFoundError: If document not found
            RuntimeError: If document processing fails
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if loader dependencies are available.

        Returns:
            True if all required dependencies are installed
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """
        Return loader identifier for logging and configuration.

        Returns:
            Human-readable loader name
        """
        pass
