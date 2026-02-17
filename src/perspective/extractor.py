"""
Perspective Extraction Service

This module extracts perspectives (pro/con/neutral) from text chunks
using the existing LLM infrastructure from src/chat.py.

Key Features:
- Reuses existing ChatEngine LLM pipeline
- Batch processing for efficiency
- Structured JSON output parsing
- Retry logic with exponential backoff
- Caching to avoid re-processing
- Integration with ingestion pipeline
"""

import asyncio
import hashlib
import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.perspective.models import (
    ExtractionResult,
    PerspectiveMetadata,
    PerspectiveType,
    SourceType,
    StanceType,
)
from src.perspective.prompts import (
    build_batch_prompt,
    build_classification_prompt,
    build_conflict_prompt,
    build_domain_extraction_prompt,
)


@dataclass
class ExtractionCache:
    """
    Simple file-based cache for extraction results.

    Stores extraction results by text hash to avoid re-processing.
    """

    cache_dir: str = "data/perspective_cache"
    enabled: bool = True

    def __post_init__(self):
        if self.enabled:
            os.makedirs(self.cache_dir, exist_ok=True)

    def _get_cache_path(self, text: str) -> Path:
        """Get cache file path for text."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
        return Path(self.cache_dir) / f"{text_hash}.json"

    def get(self, text: str) -> Optional[ExtractionResult]:
        """Get cached extraction result."""
        if not self.enabled:
            return None

        cache_path = self._get_cache_path(text)
        if cache_path.exists():
            try:
                with open(cache_path, "r") as f:
                    data = json.load(f)
                return ExtractionResult(**data)
            except Exception:
                return None
        return None

    def set(self, text: str, result: ExtractionResult) -> None:
        """Cache extraction result."""
        if not self.enabled:
            return

        cache_path = self._get_cache_path(text)
        try:
            with open(cache_path, "w") as f:
                json.dump(result.__dict__, f)
        except Exception:
            pass


class PerspectiveExtractor:
    """
    Extracts perspectives from text chunks using existing LLM.

    This service integrates with the existing ChatEngine to classify
    text chunks into perspectives (pro/con/neutral) with confidence scores.

    Usage:
        from src.chat import ChatEngine
        from src.perspective import PerspectiveExtractor

        chat_engine = ChatEngine(config, logger)
        chat_engine.initialize()

        extractor = PerspectiveExtractor(chat_engine, config, logger)
        results = await extractor.extract_batch(chunks)
    """

    def __init__(
        self,
        chat_engine: Any,
        config: Dict[str, Any],
        logger: logging.Logger,
    ):
        """
        Initialize perspective extractor.

        Args:
            chat_engine: Initialized ChatEngine instance
            config: Configuration dictionary
            logger: Logger instance
        """
        self.chat_engine = chat_engine
        self.config = config
        self.logger = logger

        perspective_config = config.get("perspectives", {})
        self.batch_size = perspective_config.get("extraction_batch_size", 10)
        self.confidence_threshold = perspective_config.get("confidence_threshold", 0.6)
        self.max_retries = perspective_config.get("max_retries", 3)
        self.retry_delay = perspective_config.get("retry_delay_seconds", 2)

        self.cache = ExtractionCache(
            cache_dir=config.get("paths", {}).get(
                "perspective_cache_dir", "data/perspective_cache"
            ),
            enabled=perspective_config.get("cache_enabled", True),
        )

        self.logger.info("PerspectiveExtractor initialized")

    async def extract_single(
        self,
        text: str,
        chunk_id: str = "",
        domain_context: Optional[str] = None,
        source_type: str = "unknown",
    ) -> ExtractionResult:
        """
        Extract perspective from a single text chunk.

        Args:
            text: Text chunk to classify
            chunk_id: Unique identifier for the chunk
            domain_context: Optional domain hint for better accuracy
            source_type: Type of source (for metadata)

        Returns:
            ExtractionResult with perspective classification
        """
        cached = self.cache.get(text)
        if cached:
            cached.chunk_id = chunk_id
            self.logger.debug(f"Using cached extraction for chunk {chunk_id}")
            return cached

        start_time = time.time()

        for attempt in range(self.max_retries):
            try:
                prompt = build_classification_prompt(text, domain_context)

                response = await self._generate_response(prompt)

                result = self._parse_single_response(response, chunk_id, source_type)

                result.processing_time = time.time() - start_time
                result.raw_response = response

                self.cache.set(text, result)

                return result

            except Exception as e:
                self.logger.warning(
                    f"Extraction attempt {attempt + 1} failed for chunk {chunk_id}: {e}"
                )
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))

        self.logger.error(f"All extraction attempts failed for chunk {chunk_id}")
        return ExtractionResult(
            chunk_id=chunk_id,
            perspective_type=PerspectiveType.UNCLASSIFIED.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.0,
            processing_time=time.time() - start_time,
        )

    async def extract_batch(
        self,
        chunks: List[Dict[str, Any]],
        domain_context: Optional[str] = None,
    ) -> List[ExtractionResult]:
        """
        Extract perspectives from multiple chunks in batches.

        Uses batch processing for efficiency with LLM.

        Args:
            chunks: List of chunk dictionaries with 'text' and 'chunk_id'
            domain_context: Optional domain hint

        Returns:
            List of ExtractionResult objects
        """
        results = []
        uncached_chunks = []
        uncached_indices = []

        for idx, chunk in enumerate(chunks):
            text = chunk.get("text", chunk.get("page_content", ""))
            cached = self.cache.get(text)

            if cached:
                cached.chunk_id = chunk.get("chunk_id", str(idx))
                results.append((idx, cached))
            else:
                uncached_chunks.append(text)
                uncached_indices.append(idx)

        results.sort(key=lambda x: x[0])
        final_results = [r[1] for r in results]

        if uncached_chunks:
            batch_results = await self._process_batch(
                uncached_chunks, uncached_indices, domain_context
            )

            for orig_idx, result in batch_results:
                chunk = chunks[orig_idx]
                result.chunk_id = chunk.get("chunk_id", str(orig_idx))
                source_type = chunk.get("source_type", "unknown")

                text = chunk.get("text", chunk.get("page_content", ""))
                self.cache.set(text, result)

            for orig_idx, result in batch_results:
                final_results.append(result)

        return final_results

    async def _process_batch(
        self,
        texts: List[str],
        indices: List[int],
        domain_context: Optional[str] = None,
    ) -> List[Tuple[int, ExtractionResult]]:
        """
        Process a batch of texts through LLM.

        Args:
            texts: List of text strings
            indices: Original indices for result mapping
            domain_context: Optional domain hint

        Returns:
            List of (original_index, ExtractionResult) tuples
        """
        results = []

        for batch_start in range(0, len(texts), self.batch_size):
            batch_end = min(batch_start + self.batch_size, len(texts))
            batch_texts = texts[batch_start:batch_end]
            batch_indices = indices[batch_start:batch_end]

            start_time = time.time()

            for attempt in range(self.max_retries):
                try:
                    prompt = build_batch_prompt(batch_texts, domain_context)
                    response = await self._generate_response(prompt)

                    batch_results = self._parse_batch_response(
                        response, batch_indices, batch_texts
                    )

                    for orig_idx, result in batch_results:
                        result.processing_time = (time.time() - start_time) / len(
                            batch_texts
                        )
                        results.append((orig_idx, result))

                    break

                except Exception as e:
                    self.logger.warning(
                        f"Batch extraction attempt {attempt + 1} failed: {e}"
                    )
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(self.retry_delay * (attempt + 1))
                    else:
                        self.logger.error(
                            f"All batch extraction attempts failed for batch starting at {batch_start}"
                        )
                        for orig_idx in batch_indices:
                            results.append(
                                (
                                    orig_idx,
                                    ExtractionResult(
                                        chunk_id=str(orig_idx),
                                        perspective_type=PerspectiveType.UNCLASSIFIED.value,
                                        stance=StanceType.NEUTRAL.value,
                                        confidence=0.0,
                                    ),
                                )
                            )

        return results

    async def _generate_response(self, prompt: str) -> str:
        """
        Generate response using existing LLM infrastructure.

        Args:
            prompt: The prompt to send to LLM

        Returns:
            Generated text response
        """
        if hasattr(self.chat_engine, "generate_answer_async"):
            response = await self.chat_engine.generate_answer_async(prompt)
        elif (
            hasattr(self.chat_engine, "llm_pipeline") and self.chat_engine.llm_pipeline
        ):
            import asyncio

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, self._generate_sync, prompt)
        elif hasattr(self.chat_engine, "generate_answer"):
            response = self.chat_engine.generate_answer(prompt)
        else:
            raise RuntimeError("ChatEngine does not have a valid generation method")

        return response

    def _generate_sync(self, prompt: str) -> str:
        """Synchronous generation fallback."""
        if self.chat_engine.llm_pipeline is None:
            raise RuntimeError("LLM pipeline not initialized")

        response = self.chat_engine.llm_pipeline(
            prompt,
            max_new_tokens=512,
            temperature=0.1,
            do_sample=False,
            pad_token_id=self.chat_engine.tokenizer.eos_token_id,
        )

        generated_text = response[0]["generated_text"]
        answer = generated_text[len(prompt) :].strip()

        return answer

    def _parse_single_response(
        self,
        response: str,
        chunk_id: str,
        source_type: str,
    ) -> ExtractionResult:
        """
        Parse LLM response for single-chunk classification.

        Args:
            response: Raw LLM response
            chunk_id: Chunk identifier
            source_type: Source type

        Returns:
            ExtractionResult
        """
        try:
            json_match = re.search(r"\{[^{}]*\}", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = self._extract_key_value_fields(response)

            perspective = self._normalize_perspective(
                data.get("perspective", data.get("perspective_type", "neutral"))
            )
            stance = self._normalize_stance(data.get("stance", "neutral"))
            confidence = float(data.get("confidence", 0.5))
            topics = data.get("topics", [])
            if isinstance(topics, str):
                topics = [t.strip() for t in topics.split(",")]
            claims = data.get("claims", [])
            if isinstance(claims, str):
                claims = [c.strip() for c in claims.split(",")]

            return ExtractionResult(
                chunk_id=chunk_id,
                perspective_type=perspective,
                stance=stance,
                confidence=confidence,
                domain_tags=[],
                topics=topics,
                key_claims=claims,
            )

        except Exception as e:
            self.logger.warning(f"Failed to parse response: {e}")
            return ExtractionResult(
                chunk_id=chunk_id,
                perspective_type=PerspectiveType.UNCLASSIFIED.value,
                stance=StanceType.NEUTRAL.value,
                confidence=0.0,
            )

    def _parse_batch_response(
        self,
        response: str,
        indices: List[int],
        texts: List[str],
    ) -> List[Tuple[int, ExtractionResult]]:
        """
        Parse batch LLM response.

        Args:
            response: Raw LLM response
            indices: Original indices
            texts: Original texts (for fallback single extraction)

        Returns:
            List of (index, ExtractionResult) tuples
        """
        results = []

        try:
            json_match = re.search(r"\[.*\]", response, re.DOTALL)
            if json_match:
                data_list = json.loads(json_match.group())
            else:
                data_list = []

            for data in data_list:
                idx = data.get("index", len(results))
                if idx not in indices:
                    idx = (
                        indices[len(results)]
                        if len(results) < len(indices)
                        else len(results)
                    )

                perspective = self._normalize_perspective(
                    data.get("perspective", "neutral")
                )
                stance = self._normalize_stance(data.get("stance", "neutral"))
                confidence = float(data.get("confidence", 0.5))

                topics = data.get("topics", [])
                if isinstance(topics, str):
                    topics = [t.strip() for t in topics.split(",")]

                claims = data.get("claims", [])
                if isinstance(claims, str):
                    claims = [c.strip() for c in claims.split(",")]

                results.append(
                    (
                        idx,
                        ExtractionResult(
                            chunk_id=str(idx),
                            perspective_type=perspective,
                            stance=stance,
                            confidence=confidence,
                            topics=topics,
                            key_claims=claims,
                        ),
                    )
                )

            for idx in indices:
                if not any(r[0] == idx for r in results):
                    results.append(
                        (
                            idx,
                            ExtractionResult(
                                chunk_id=str(idx),
                                perspective_type=PerspectiveType.UNCLASSIFIED.value,
                                stance=StanceType.NEUTRAL.value,
                                confidence=0.0,
                            ),
                        )
                    )

        except Exception as e:
            self.logger.warning(f"Failed to parse batch response: {e}")
            for idx in indices:
                results.append(
                    (
                        idx,
                        ExtractionResult(
                            chunk_id=str(idx),
                            perspective_type=PerspectiveType.UNCLASSIFIED.value,
                            stance=StanceType.NEUTRAL.value,
                            confidence=0.0,
                        ),
                    )
                )

        return results

    def _normalize_perspective(self, value: str) -> str:
        """Normalize perspective string to valid type."""
        value_lower = value.lower().strip()

        mapping = {
            "pro": PerspectiveType.PRO.value,
            "support": PerspectiveType.PRO.value,
            "supporting": PerspectiveType.PRO.value,
            "positive": PerspectiveType.PRO.value,
            "con": PerspectiveType.CON.value,
            "oppose": PerspectiveType.CON.value,
            "opposing": PerspectiveType.CON.value,
            "negative": PerspectiveType.CON.value,
            "neutral": PerspectiveType.NEUTRAL.value,
            "factual": PerspectiveType.NEUTRAL.value,
            "informational": PerspectiveType.NEUTRAL.value,
            "viewpoint_a": PerspectiveType.VIEWPOINT_A.value,
            "viewpoint b": PerspectiveType.VIEWPOINT_B.value,
            "viewpoint_b": PerspectiveType.VIEWPOINT_B.value,
        }

        return mapping.get(value_lower, PerspectiveType.NEUTRAL.value)

    def _normalize_stance(self, value: str) -> str:
        """Normalize stance string to valid type."""
        value_lower = value.lower().strip()

        mapping = {
            "supportive": StanceType.SUPPORTIVE.value,
            "support": StanceType.SUPPORTIVE.value,
            "positive": StanceType.SUPPORTIVE.value,
            "critical": StanceType.CRITICAL.value,
            "criticize": StanceType.CRITICAL.value,
            "negative": StanceType.CRITICAL.value,
            "skeptical": StanceType.SKEPTICAL.value,
            "skeptic": StanceType.SKEPTICAL.value,
            "questioning": StanceType.SKEPTICAL.value,
            "neutral": StanceType.NEUTRAL.value,
            "balanced": StanceType.NEUTRAL.value,
        }

        return mapping.get(value_lower, StanceType.NEUTRAL.value)

    def _extract_key_value_fields(self, text: str) -> Dict[str, Any]:
        """Extract key-value fields from non-JSON response."""
        result = {}

        patterns = {
            "perspective": r"perspective[:\s]+(\w+)",
            "stance": r"stance[:\s]+(\w+)",
            "confidence": r"confidence[:\s]+([0-9.]+)",
            "topics": r"topics[:\s]+\[([^\]]+)\]",
            "claims": r"claims[:\s]+\[([^\]]+)\]",
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result[key] = match.group(1)

        return result

    def needs_manual_review(self, result: ExtractionResult) -> bool:
        """
        Check if extraction result needs manual review.

        Args:
            result: Extraction result to check

        Returns:
            True if confidence below threshold
        """
        return result.confidence < self.confidence_threshold


def create_extractor(
    chat_engine: Any,
    config: Dict[str, Any],
    logger: logging.Logger,
) -> PerspectiveExtractor:
    """
    Factory function to create PerspectiveExtractor.

    Args:
        chat_engine: Initialized ChatEngine
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        PerspectiveExtractor instance
    """
    return PerspectiveExtractor(chat_engine, config, logger)
