"""
Knowledge Graph Provider Interface.

Defines the contract for knowledge graph implementations in ALP.
Enables swapping between NetworkX and Neo4j backends without breaking consumers.

Example:
    >>> class MyKGProvider(ABCKnowledgeGraphProvider):
    ...     def add_node(self, node_id: str, data: NodeData) -> None:
    ...         pass  # Implementation here
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class NodeData:
    """Represents a node in the knowledge graph.

    Attributes:
        label: Human-readable name for the node.
        node_type: Type of node (e.g., 'concept', 'entity', 'document').
        source_file: File where this node was extracted from.
        source_location: Specific location in source (line number, etc.).
        metadata: Additional properties as key-value pairs.
    """

    label: str
    node_type: str
    source_file: str | None = None
    source_location: str | None = None
    metadata: dict[str, str] | None = None


@dataclass(frozen=True)
class EdgeData:
    """Represents an edge (relationship) between two nodes.

    Attributes:
        source: ID of the source node.
        target: ID of the target node.
        relation: Type of relationship (e.g., 'depends_on', 'references').
        confidence: Confidence score from 0.0 to 1.0.
        source_file: File where this edge was extracted from.
        source_location: Specific location in source.
        weight: Optional weight for the edge (default 1.0).
    """

    source: str
    target: str
    relation: str
    confidence: float
    source_file: str | None = None
    source_location: str | None = None
    weight: float = 1.0


@dataclass(frozen=True)
class KnowledgeGraphStats:
    """Statistics about the knowledge graph.

    Attributes:
        node_count: Total number of nodes.
        edge_count: Total number of edges.
        node_types: Mapping of node types to their counts.
        relation_types: Mapping of relation types to their counts.
    """

    node_count: int
    edge_count: int
    node_types: dict[str, int]
    relation_types: dict[str, int]


class ABCKnowledgeGraphProvider(ABC):
    """Abstract base class for knowledge graph providers.

    This interface defines the contract that all knowledge graph
    implementations must follow. It enables:

    - Swapping between NetworkX and Neo4j backends
    - Testing with mock implementations
    - Future extension to other graph databases

    Implementations must be thread-safe if used in concurrent contexts.
    """

    @abstractmethod
    def connect(self) -> bool:
        """Establish a connection or initialize the graph backend."""
        ...

    @abstractmethod
    def disconnect(self) -> None:
        """Close any active backend resources."""
        ...

    @abstractmethod
    def is_connected(self) -> bool:
        """Report whether the backend is ready for graph operations."""
        ...

    @abstractmethod
    def add_node(self, node_id: str, data: NodeData) -> None:
        """Add a node to the knowledge graph.

        Args:
            node_id: Unique identifier for the node.
            data: Node data containing label, type, and metadata.

        Raises:
            ValueError: If node_id is empty or data is invalid.
        """
        ...

    @abstractmethod
    def add_edge(self, edge_id: str, data: EdgeData) -> None:
        """Add an edge (relationship) to the knowledge graph.

        Args:
            edge_id: Unique identifier for the edge.
            data: Edge data containing source, target, and relation.

        Raises:
            ValueError: If edge_id is empty or data is invalid.
            KeyError: If source or target nodes don't exist.
        """
        ...

    @abstractmethod
    def get_node(self, node_id: str) -> NodeData | None:
        """Retrieve a node by its ID.

        Args:
            node_id: Unique identifier of the node.

        Returns:
            NodeData if found, None otherwise.
        """
        ...

    @abstractmethod
    def get_neighbors(self, node_id: str) -> Iterator[tuple[str, EdgeData]]:
        """Get all neighbors of a node with their edge data.

        Args:
            node_id: Unique identifier of the node.

        Yields:
            Tuples of (neighbor_node_id, edge_data).
        """
        ...

    @abstractmethod
    def iter_nodes(self) -> Iterator[tuple[str, NodeData]]:
        """Iterate through all nodes in the graph with their metadata."""
        ...

    @abstractmethod
    def search_nodes(self, query: str, limit: int = 10) -> Iterator[NodeData]:
        """Search nodes by label (partial match).

        Args:
            query: Search string to match against node labels.
            limit: Maximum number of results to return.

        Yields:
            NodeData objects matching the query.
        """
        ...

    @abstractmethod
    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        """Find the shortest path between two nodes.

        Args:
            source_id: Starting node ID.
            target_id: Target node ID.

        Returns:
            List of node IDs forming the path, or None if no path exists.
        """
        ...

    @abstractmethod
    def get_stats(self) -> KnowledgeGraphStats:
        """Get statistics about the knowledge graph.

        Returns:
            KnowledgeGraphStats with counts and type distributions.
        """
        ...

    @abstractmethod
    def save(self, path: str) -> None:
        """Save the graph to disk.

        Args:
            path: File path where the graph will be saved.

        Raises:
            IOError: If the graph cannot be saved to the specified path.
        """
        ...

    @abstractmethod
    def load(self, path: str) -> None:
        """Load the graph from disk.

        Args:
            path: File path from which to load the graph.

        Raises:
            IOError: If the graph cannot be loaded from the specified path.
            ValueError: If the file contains invalid data.
        """
        ...

    @abstractmethod
    def clear(self) -> None:
        """Remove all nodes and edges from the graph."""
        ...
