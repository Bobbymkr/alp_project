"""
Text Chunker Module for ALP

Extracted from src/ingest.py for modular architecture.
Handles text splitting into manageable chunks.

This module provides:
- Text chunking with configurable size and overlap
- LangChain integration for intelligent splitting
- Chunk validation

Dependencies:
- LangChain for text splitting
- src.utils for logging utilities
"""

import logging
from typing import Any, Dict, List, Optional

__all__ = [
    "TextChunker",
    "create_text_chunker",
    "RecursiveCharacterTextSplitter",
    "Document",
]

# LangChain for text chunking
try:
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except (ImportError, ValueError):
        try:
            from langchain.text_splitter import RecursiveCharacterTextSplitter
        except (ImportError, ValueError) as e:
            raise ImportError("LangChain text splitter not available") from e

    try:
        from langchain_core.documents import Document
    except (ImportError, ValueError):
        try:
            from langchain.schema import Document
        except (ImportError, ValueError) as e:
            raise ImportError("LangChain Document not available") from e

    LANGCHAIN_AVAILABLE = True
except (ImportError, ValueError):
    LANGCHAIN_AVAILABLE = False

    class Document:
        def __init__(self, page_content: str, metadata: Dict[str, Any] = None):
            self.page_content = page_content
            self.metadata = metadata or {}


class TextChunker:
    """
    Breaks long text into smaller, manageable pieces (chunks).

    Why do we need this? AI models can only process limited amounts of text
    at once. A 300-page book is too large, so we split it into smaller chunks
    (like paragraphs or sections) that the AI can handle.

    The chunker is smart:
    - It tries to split at natural boundaries (paragraphs, sentences)
    - It keeps related information together
    - Each chunk is about 500 characters (roughly 1-2 paragraphs)
    - Chunks overlap slightly to maintain context

    IMPORTANT: chunk_size is in CHARACTERS, not words or tokens.
    - 500 characters ~ 125 tokens ~ 1-2 paragraphs

    Responsibilities:
    - Split text into optimal-sized chunks
    - Preserve meaning (don't split mid-sentence)
    - Attach metadata (source file, page number) to each chunk
    - Validate chunk quality
    - Cache chunking results to avoid redundant processing

    Example:
        >>> chunker = TextChunker(config, logger)
        >>> chunks = chunker.chunk_text(long_text, metadata)
        >>> print(f"Created {len(chunks)} chunks")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize text chunker.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self._chunk_cache = {}  # Cache for chunking results

        # Load from existing config structure
        text_config = config.get("text_processing", {})
        self.chunk_size = text_config.get("chunk_size", 500)  # characters
        self.chunk_overlap = text_config.get("chunk_overlap", 50)  # characters
        self.separators = text_config.get("separators", ["\n\n", "\n", ". ", " ", ""])
        self.min_chunk_size = text_config.get("min_chunk_size", 100)
        self.max_chunk_size = text_config.get("max_chunk_size", 1000)

        # Initialize LangChain text splitter
        if LANGCHAIN_AVAILABLE:
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                separators=self.separators,
                length_function=len,  # Count characters, not tokens
            )
        else:
            self.text_splitter = None
            self.logger.warning("LangChain not available. Text chunking will not work.")

    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Document]:
        """
        Split text into chunks with metadata.

        Implements fail-soft: returns empty list on error instead of crashing.

        Args:
            text: Text to chunk
            metadata: Metadata to attach to each chunk (source_file, file_hash, etc.)

        Returns:
            List of LangChain Document objects with metadata attached
        """
        if not LANGCHAIN_AVAILABLE:
            error_msg = "LangChain not available. Cannot chunk text."
            self.logger.error(error_msg)
            return []

        if not text or not text.strip():
            self.logger.warning("Empty text provided for chunking")
            return []

        try:
            # Generate cache key from text content and chunking parameters
            cache_key = (
                text,
                self.chunk_size,
                self.chunk_overlap,
                tuple(self.separators),
            )

            # Check if results are in cache
            if cache_key in self._chunk_cache:
                self.logger.debug("Cache hit for text chunking")
                cached_chunks = self._chunk_cache[cache_key]
                # Copy chunks to avoid metadata contamination
                result_chunks = []
                for chunk in cached_chunks:
                    new_chunk = Document(
                        page_content=chunk.page_content, metadata=metadata.copy()
                    )
                    new_chunk.metadata.update(chunk.metadata)
                    result_chunks.append(new_chunk)
                return result_chunks

            # Create initial document
            initial_doc = Document(page_content=text, metadata=metadata.copy())

            # Split into chunks using LangChain
            chunks = self.text_splitter.split_documents([initial_doc])

            # Add chunk-specific metadata to each chunk
            for idx, chunk in enumerate(chunks):
                # Add chunk index to metadata
                chunk.metadata["chunk_index"] = idx
                chunk.metadata["total_chunks"] = len(chunks)
                chunk.metadata["chunk_size"] = len(chunk.page_content)

                # Ensure all original metadata is preserved
                for key, value in metadata.items():
                    if key not in chunk.metadata:
                        chunk.metadata[key] = value

            # Cache the results (without metadata to allow reuse)
            cache_chunks = []
            for chunk in chunks:
                cache_chunk = Document(
                    page_content=chunk.page_content,
                    metadata={
                        "chunk_index": chunk.metadata["chunk_index"],
                        "total_chunks": chunk.metadata["total_chunks"],
                        "chunk_size": chunk.metadata["chunk_size"],
                    },
                )
                cache_chunks.append(cache_chunk)
            self._chunk_cache[cache_key] = cache_chunks

            self.logger.info(
                f"Text chunked into {len(chunks)} chunks (chunk_size: {self.chunk_size} chars)"
            )
            return chunks

        except Exception as e:
            error_msg = f"Error chunking text: {str(e)}"
            self.logger.error(error_msg)
            return []

    def validate_chunks(self, chunks: List[Document]) -> bool:
        """
        Validate that chunks meet quality requirements.

        Validates:
        - Chunks are not empty
        - Chunk sizes are within min/max bounds
        - All chunks have required metadata
        - Chunk count is reasonable

        Args:
            chunks: List of Document chunk objects

        Returns:
            True if all chunks are valid, False otherwise
        """
        if not chunks:
            self.logger.warning("No chunks to validate")
            return False

        try:
            valid_count = 0
            invalid_reasons = []

            for idx, chunk in enumerate(chunks):
                # Check chunk is not empty
                if not chunk.page_content or not chunk.page_content.strip():
                    invalid_reasons.append(f"Chunk {idx} is empty")
                    continue

                # Check chunk size
                chunk_size = len(chunk.page_content)
                if chunk_size < self.min_chunk_size:
                    invalid_reasons.append(
                        f"Chunk {idx} too small ({chunk_size} < {self.min_chunk_size})"
                    )
                    continue

                if chunk_size > self.max_chunk_size:
                    invalid_reasons.append(
                        f"Chunk {idx} too large ({chunk_size} > {self.max_chunk_size})"
                    )
                    continue

                # Check required metadata
                required_metadata = ["chunk_index", "total_chunks", "chunk_size"]
                missing_metadata = [
                    key for key in required_metadata if key not in chunk.metadata
                ]
                if missing_metadata:
                    invalid_reasons.append(
                        f"Chunk {idx} missing metadata: {missing_metadata}"
                    )
                    continue

                valid_count += 1

            # Log validation results
            if invalid_reasons:
                self.logger.warning(
                    f"Chunk validation found {len(invalid_reasons)} issues: {invalid_reasons[:5]}"
                )
                if len(invalid_reasons) > 5:
                    self.logger.warning(
                        f"... and {len(invalid_reasons) - 5} more issues"
                    )

            # Consider valid if at least 80% of chunks are valid
            validity_ratio = valid_count / len(chunks) if chunks else 0
            is_valid = validity_ratio >= 0.8

            if is_valid:
                self.logger.debug(
                    f"Chunk validation passed: {valid_count}/{len(chunks)} chunks valid"
                )
            else:
                self.logger.warning(
                    f"Chunk validation failed: {valid_count}/{len(chunks)} chunks valid ({validity_ratio:.1%})"
                )

            return is_valid

        except Exception as e:
            error_msg = f"Error validating chunks: {str(e)}"
            self.logger.error(error_msg)
            return False


def create_text_chunker(config: Dict[str, Any], logger: logging.Logger) -> TextChunker:
    """
    Factory function to create TextChunker instance.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        TextChunker instance
    """
    return TextChunker(config, logger)
