"""
Perspective Integration Module

This module provides integration between the perspective extraction
system and the existing ingestion pipeline.

It hooks into the ingestion workflow to:
1. Extract perspectives from chunks during ingestion
2. Add perspective metadata to ChromaDB documents
3. Run conflict detection on new chunks
4. Update domain statistics
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional

from src.perspective.models import (
    ExtractionResult,
    PerspectiveMetadata,
    SourceAuthority,
)
from src.perspective.confidence import ConfidenceCalculator


class PerspectivePipelineIntegration:
    """
    Integrates perspective extraction into the ingestion pipeline.

    This class provides the bridge between the existing ingestion
    pipeline and the new multi-perspective system.

    Usage:
        integration = PerspectivePipelineIntegration(config, logger)

        # During ingestion, extract perspectives for chunks
        enriched_metadata = await integration.process_chunks(
            chunks, source_type, domain
        )
    """

    def __init__(
        self,
        config: Dict[str, Any],
        logger: logging.Logger,
        chat_engine: Optional[Any] = None,
        embedder: Optional[Any] = None,
    ):
        """
        Initialize perspective integration.

        Args:
            config: Configuration dictionary
            logger: Logger instance
            chat_engine: Optional ChatEngine for LLM-based extraction
            embedder: Optional EmbeddingGenerator for conflict detection
        """
        self.config = config
        self.logger = logger
        self.chat_engine = chat_engine
        self.embedder = embedder

        self.perspectives_enabled = config.get("features", {}).get(
            "perspectives_enabled", False
        )
        perspective_config = config.get("perspectives", {})
        self.enabled = (
            perspective_config.get("enabled", False) and self.perspectives_enabled
        )

        self.extractor = None
        self.confidence_calculator = ConfidenceCalculator(config, logger)
        self.conflict_detector = None

        if self.enabled:
            self.logger.info("PerspectivePipelineIntegration enabled")
        else:
            self.logger.info("PerspectivePipelineIntegration disabled")

    def set_chat_engine(self, chat_engine: Any) -> None:
        """Set the chat engine for LLM-based extraction."""
        self.chat_engine = chat_engine
        if self.enabled and chat_engine:
            from src.perspective.extractor import PerspectiveExtractor

            self.extractor = PerspectiveExtractor(chat_engine, self.config, self.logger)
            self.logger.info("Perspective extractor initialized")

    def set_embedder(self, embedder: Any) -> None:
        """Set the embedder for conflict detection."""
        self.embedder = embedder
        if self.enabled and embedder and self.chat_engine:
            from src.perspective.conflict import ConflictDetector

            self.conflict_detector = ConflictDetector(
                embedder, self.chat_engine, self.config, self.logger
            )
            self.logger.info("Conflict detector initialized")

    async def process_chunks(
        self,
        chunks: List[Any],
        source_type: str,
        source_path: str,
        domain: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Process chunks to extract perspectives and add metadata.

        Args:
            chunks: List of chunk objects (LangChain Document or dict)
            source_type: Type of source (pdf, youtube, etc.)
            source_path: Path or URL of source
            domain: Optional domain hint for extraction

        Returns:
            List of enriched metadata dictionaries
        """
        if not self.enabled:
            return [
                self._create_default_metadata(chunk, source_type) for chunk in chunks
            ]

        if self.extractor is None:
            self.logger.warning("Extractor not initialized, using default metadata")
            return [
                self._create_default_metadata(chunk, source_type) for chunk in chunks
            ]

        start_time = time.time()

        chunk_data = []
        for idx, chunk in enumerate(chunks):
            text = self._get_chunk_text(chunk)
            chunk_id = self._generate_chunk_id(source_path, idx)
            chunk_data.append(
                {
                    "text": text,
                    "chunk_id": chunk_id,
                    "source_type": source_type,
                }
            )

        try:
            extraction_results = await self.extractor.extract_batch(
                chunk_data, domain_context=domain
            )
        except Exception as e:
            self.logger.error(f"Perspective extraction failed: {e}")
            return [
                self._create_default_metadata(chunk, source_type) for chunk in chunks
            ]

        enriched_metadata = []
        for idx, (chunk, result) in enumerate(zip(chunks, extraction_results)):
            metadata = result.to_metadata(source_type)

            metadata_dict = metadata.to_dict()

            existing_metadata = self._get_chunk_metadata(chunk)
            combined = {**existing_metadata, **metadata_dict}

            enriched_metadata.append(combined)

        elapsed = time.time() - start_time
        self.logger.info(
            f"Processed {len(chunks)} chunks for perspectives in {elapsed:.2f}s"
        )

        return enriched_metadata

    def process_chunks_sync(
        self,
        chunks: List[Any],
        source_type: str,
        source_path: str,
        domain: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Synchronous wrapper for process_chunks.

        Args:
            Same as process_chunks

        Returns:
            List of enriched metadata dictionaries
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        if loop.is_running():
            return self._process_chunks_fallback(chunks, source_type, source_path)

        return loop.run_until_complete(
            self.process_chunks(chunks, source_type, source_path, domain)
        )

    def _process_chunks_fallback(
        self,
        chunks: List[Any],
        source_type: str,
        source_path: str,
    ) -> List[Dict[str, Any]]:
        """Fallback for when async processing is not available."""
        return [self._create_default_metadata(chunk, source_type) for chunk in chunks]

    def _create_default_metadata(
        self,
        chunk: Any,
        source_type: str,
    ) -> Dict[str, Any]:
        """Create default perspective metadata for a chunk."""
        metadata = PerspectiveMetadata.unclassified()
        metadata.source_type = source_type

        existing = self._get_chunk_metadata(chunk)
        return {**existing, **metadata.to_dict()}

    def _get_chunk_text(self, chunk: Any) -> str:
        """Extract text from chunk object."""
        if hasattr(chunk, "page_content"):
            return chunk.page_content
        elif isinstance(chunk, dict):
            return chunk.get("text", chunk.get("page_content", ""))
        return str(chunk)

    def _get_chunk_metadata(self, chunk: Any) -> Dict[str, Any]:
        """Extract metadata from chunk object."""
        if hasattr(chunk, "metadata"):
            return chunk.metadata.copy() if chunk.metadata else {}
        elif isinstance(chunk, dict):
            return chunk.get("metadata", {}).copy()
        return {}

    def _generate_chunk_id(self, source_path: str, chunk_index: int) -> str:
        """Generate unique chunk ID."""
        import hashlib

        combined = f"{source_path}_{chunk_index}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    def calculate_confidence(
        self,
        metadata: Dict[str, Any],
        vector_similarity: float = 0.5,
    ) -> float:
        """
        Calculate confidence score for chunk metadata.

        Args:
            metadata: Chunk metadata dictionary
            vector_similarity: Retrieval similarity score

        Returns:
            Confidence score (0.0-1.0)
        """
        return self.confidence_calculator.calculate_from_metadata(
            metadata, vector_similarity
        )

    def get_source_type(self, source_path: str, metadata: Optional[Dict] = None) -> str:
        """
        Detect source type from path and metadata.

        Args:
            source_path: Source file path or URL
            metadata: Optional metadata dictionary

        Returns:
            Source type string
        """
        return SourceAuthority.detect_source_type(source_path, metadata)


def create_perspective_integration(
    config: Dict[str, Any],
    logger: logging.Logger,
    chat_engine: Optional[Any] = None,
    embedder: Optional[Any] = None,
) -> PerspectivePipelineIntegration:
    """
    Factory function to create PerspectivePipelineIntegration.

    Args:
        config: Configuration dictionary
        logger: Logger instance
        chat_engine: Optional ChatEngine
        embedder: Optional EmbeddingGenerator

    Returns:
        PerspectivePipelineIntegration instance
    """
    return PerspectivePipelineIntegration(config, logger, chat_engine, embedder)
