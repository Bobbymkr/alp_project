"""
Knowledge Graph Interfaces for ALP.

Defines the abstract base class and data structures for
Knowledge Graph providers (NetworkX and Neo4j).

Principle #8: Swappable Architecture (Graph backend can be swapped).

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class Node:
    """A node (entity or concept) in the knowledge graph."""
    id: str                 # Unique identifier (e.g., "artificial_intelligence")
    label: str              # User-friendly label (e.g., "Artificial Intelligence")
    type: str               # Node category (e.g., "Concept", "Entity", "Person")
    properties: Dict[str, Any] # Additional attributes


@dataclass
class Edge:
    """An edge (relationship) between two nodes in the knowledge graph."""
    source_id: str          # ID of the source node
    target_id: str          # ID of the target node
    relationship: str       # Type of relationship (e.g., "IS_A", "AFFECTS")
    properties: Dict[str, Any] # Evidence chunks, confidence scores, etc.


class KnowledgeGraphProvider(ABC):
    """
    Abstract base class for all Knowledge Graph implementations.
    Provides methods for adding nodes/edges, finding paths, and querying.
    """

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection or initialize the local DB."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection to the database."""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Check if the provider is currently connected."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all data from the graph (handle with care)."""
        pass

    # Node Operations

    @abstractmethod
    def add_node(self, node: Node) -> bool:
        """Add or update a node in the graph."""
        pass

    @abstractmethod
    def get_node(self, node_id: str) -> Optional[Node]:
        """Retrieve a node by its ID."""
        pass

    @abstractmethod
    def delete_node(self, node_id: str) -> bool:
        """Delete a node and all connected edges."""
        pass

    # Edge Operations

    @abstractmethod
    def add_edge(self, edge: Edge) -> bool:
        """Add or update an edge between two nodes."""
        pass

    @abstractmethod
    def get_edges(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship: Optional[str] = None
    ) -> List[Edge]:
        """
        Get edges matching the criteria.
        At least one argument should typically be provided.
        """
        pass

    @abstractmethod
    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        """Delete a specific edge."""
        pass

    # Graph Queries

    @abstractmethod
    def get_neighbors(self, node_id: str, depth: int = 1) -> Dict[str, Any]:
        """
        Get all neighbors of a node up to a certain depth.
        Returns a dictionary or sub-graph representation.
        """
        pass

    @abstractmethod
    def find_path(self, start_node_id: str, end_node_id: str, max_depth: int = 3) -> List[List[str]]:
        """
        Find paths between two nodes.
        Returns a list of paths, where each path is a list of node IDs.
        """
        pass

    @abstractmethod
    def get_graph_stats(self) -> Dict[str, Any]:
        """Get statistics about the graph (node count, edge count, etc.)."""
        pass

    @abstractmethod
    def export_graph(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Export the entire graph for visualization.
        Returns a dictionary with 'nodes' and 'links' mapped to lists of dictionaries.
        """
        pass
