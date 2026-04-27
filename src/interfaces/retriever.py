"""
Retriever Interface.

Defines the contract for retrieval implementations in ALP.
Enables swapping between graph-based, vector, and hybrid retrievers.

Example:
    >>> class MyRetriever(ABCRetriever):
    ...     def retrieve(self, query: RetrievalQuery) -> list[RetrievalResult]:
    ...         pass  # Implementation here
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class RetrievalMode(Enum):
    """Retrieval mode options.

    Attributes:
        STANDARD: Standard semantic search.
        DEEP: Deep context retrieval (for long documents).
        GRAPH: Graph-based retrieval using knowledge graph.
        HYBRID: Combine vector and graph retrieval.
    """

    STANDARD = "standard"
    DEEP = "deep"
    GRAPH = "graph"
    HYBRID = "hybrid"


@dataclass(frozen=True)
class RetrievalQuery:
    """A retrieval query with options.

    Attributes:
        text: Query text.
        mode: Retrieval mode to use.
        k: Number of results to retrieve.
        filter_tags: Optional tags to filter results.
        use_graph: Whether to include graph-based retrieval.
    """

    text: str
    mode: RetrievalMode = RetrievalMode.STANDARD
    k: int = 4
    filter_tags: dict[str, str] | None = None
    use_graph: bool = False


@dataclass(frozen=True)
class RetrievalResult:
    """A retrieved chunk with metadata.

    Attributes:
        text: Content of the retrieved chunk.
        score: Relevance score (0.0 to 1.0, higher is better).
        source: Source document/file.
        location: Location in source (page, line, etc.).
        perspective: Optional perspective tag (pro/con/neutral).
        chunk_id: Unique identifier for the chunk.
    """

    text: str
    score: float
    source: str
    location: str | None = None
    perspective: str | None = None
    chunk_id: str | None = None


class RetrieverError(Exception):
    """Base exception for retriever errors."""

    pass


class RetrieverInitError(RetrieverError):
    """Raised when retriever initialization fails."""

    pass


class RetrieverQueryError(RetrieverError):
    """Raised when query execution fails."""

    pass


class ABCRetriever(ABC):
    """Abstract base class for retrieval implementations.

    This interface defines the contract that all retriever
    implementations must follow. It enables:

    - Swapping between different retrieval strategies
    - Testing with mock implementations
    - Unified API for the RAG pipeline

    Implementations should handle both standard and deep
    retrieval modes appropriately.
    """

    @abstractmethod
    def retrieve(self, query: RetrievalQuery) -> list[RetrievalResult]:
        """Retrieve relevant chunks for a query.

        Args:
            query: RetrievalQuery with text and options.

        Returns:
            List of RetrievalResult objects sorted by relevance.

        Raises:
            RetrieverQueryError: On retrieval failure.
        """
        ...

    @abstractmethod
    def retrieve_with_context(
        self,
        query: RetrievalQuery,
        context_window: int = 3,
    ) -> list[RetrievalResult]:
        """Retrieve with surrounding context chunks.

        Args:
            query: RetrievalQuery with text and options.
            context_window: Number of surrounding chunks to include.

        Returns:
            List of RetrievalResult with expanded context.

        Raises:
            RetrieverQueryError: On retrieval failure.
        """
        ...

    @abstractmethod
    def get_retriever_stats(self) -> dict[str, int | float]:
        """Get statistics about the retriever.

        Returns:
            Dictionary with retriever statistics including:
            - total_chunks: Total number of indexed chunks
            - total_documents: Total number of documents
            - avg_score: Average retrieval score from last query
            - mode: Current retrieval mode

        Raises:
            RetrieverError: On failure to get stats.
        """
        ...

    @abstractmethod
    def set_retrieval_mode(self, mode: RetrievalMode) -> None:
        """Set the retrieval mode for subsequent queries.

        Args:
            mode: RetrievalMode to use.
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """Reset the retriever state and clear any caches.

        This is useful for testing or when switching between
        different document collections.
        """
        ...
