"""
Vector Store Interface.

Defines the contract for vector store implementations.
Enables swapping between ChromaDB, FAISS, Qdrant, and other backends.

Example:
    >>> class MyVectorStore(ABCVectorStore):
    ...     def search(self, query_embedding: list[float]) -> list[SearchResult]:
    ...         pass  # Implementation here
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorConfig:
    """Configuration for vector store.

    Attributes:
        collection_name: Name of the collection.
        embedding_dim: Dimension of embedding vectors.
        distance_metric: Distance metric ('cosine', 'euclidean', 'manhattan').
        persist_directory: Directory for persistent storage.
        allow_reset: Whether to allow collection reset.
    """

    collection_name: str
    embedding_dim: int = 384
    distance_metric: str = "cosine"
    persist_directory: str | None = None
    allow_reset: bool = True


@dataclass(frozen=True)
class SearchResult:
    """Result from a vector search.

    Attributes:
        text: Text content of the chunk.
        score: Similarity score (lower is better for cosine).
        chunk_id: Unique identifier for the chunk.
        document_id: ID of the parent document.
        metadata: Additional metadata from the chunk.
    """

    text: str
    score: float
    chunk_id: str
    document_id: str | None = None
    metadata: dict[str, str] | None = None


class VectorStoreError(Exception):
    """Base exception for vector store errors."""

    pass


class VectorStoreConnectionError(VectorStoreError):
    """Raised when connection to vector store fails."""

    pass


class VectorStoreNotFoundError(VectorStoreError):
    """Raised when collection or document not found."""

    pass


class ABCVectorStore(ABC):
    """Abstract base class for vector store implementations.

    This interface defines the contract that all vector store
    implementations must follow. It enables:

    - Swapping between ChromaDB, FAISS, Qdrant backends
    - Testing with mock implementations
    - Unified API across different vector databases
    """

    @abstractmethod
    def add_texts(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, str]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """Add texts with embeddings to the store.

        Args:
            texts: List of text strings to add.
            embeddings: List of embedding vectors (same length as texts).
            metadatas: Optional metadata for each text.
            ids: Optional custom IDs (generated if not provided).

        Returns:
            List of IDs for the added texts.

        Raises:
            VectorStoreError: On failure to add texts.
        """
        ...

    @abstractmethod
    def search(
        self,
        query_embedding: list[float],
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        """Search for similar texts using embedding.

        Args:
            query_embedding: Query embedding vector.
            k: Number of results to return.
            filter_metadata: Optional metadata filter.

        Returns:
            List of SearchResult objects sorted by relevance.

        Raises:
            VectorStoreError: On search failure.
        """
        ...

    @abstractmethod
    def search_by_text(
        self,
        query_text: str,
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        """Search for similar texts using text query.

        Note: This requires the implementation to handle embedding
        the query internally.

        Args:
            query_text: Query text (will be embedded internally).
            k: Number of results to return.
            filter_metadata: Optional metadata filter.

        Returns:
            List of SearchResult objects sorted by relevance.

        Raises:
            VectorStoreError: On search failure.
        """
        ...

    @abstractmethod
    def delete(self, ids: list[str]) -> None:
        """Delete texts by their IDs.

        Args:
            ids: List of IDs to delete.

        Raises:
            VectorStoreError: On deletion failure.
        """
        ...

    @abstractmethod
    def delete_collection(self) -> None:
        """Delete the entire collection.

        Raises:
            VectorStoreError: On deletion failure.
        """
        ...

    @abstractmethod
    def get_collection_stats(self) -> dict[str, int]:
        """Get statistics about the collection.

        Returns:
            Dictionary with collection statistics.

        Raises:
            VectorStoreError: On failure to get stats.
        """
        ...

    @abstractmethod
    def persist(self) -> None:
        """Persist any in-memory data to disk.

        Raises:
            VectorStoreError: On persistence failure.
        """
        ...
