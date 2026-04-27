"""Legacy knowledge-graph contracts kept for backward compatibility."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from src.interfaces.knowledge_graph import (
    EdgeData,
    KnowledgeGraphStats,
    NodeData,
)


@dataclass
class Node:
    """A node (entity or concept) in the knowledge graph."""

    id: str
    label: str
    type: str
    properties: dict[str, Any]


@dataclass
class Edge:
    """An edge (relationship) between two nodes in the knowledge graph."""

    source_id: str
    target_id: str
    relationship: str
    properties: dict[str, Any]


class KnowledgeGraphProvider(ABC):
    """
    Legacy knowledge-graph provider contract.

    This interface remains available for older callers while newer code moves
    toward the Phase 1 abstractions in ``src.interfaces.knowledge_graph``.
    """

    def __init__(self) -> None:
        self._node_count: int = 0
        self._edge_count: int = 0

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection or initialize the local DB."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection to the database."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Check if the provider is currently connected."""

    @abstractmethod
    def clear(self) -> None:
        """Clear all data from the graph."""

    @abstractmethod
    def add_node(self, node: Node) -> bool:
        """Add or update a node in the graph."""

    @abstractmethod
    def get_node(self, node_id: str) -> Node | None:
        """Retrieve a node by its ID."""

    @abstractmethod
    def delete_node(self, node_id: str) -> bool:
        """Delete a node and all connected edges."""

    @abstractmethod
    def add_edge(self, edge: Edge) -> bool:
        """Add or update an edge between two nodes."""

    @abstractmethod
    def get_edges(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        relationship: str | None = None,
    ) -> list[Edge]:
        """Get edges matching the criteria."""

    @abstractmethod
    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        """Delete a specific edge."""

    @abstractmethod
    def get_neighbors(self, node_id: str, depth: int = 1) -> dict[str, Any]:
        """Get all neighbors of a node up to a certain depth."""

    @abstractmethod
    def find_path(
        self, start_node_id: str, end_node_id: str, max_depth: int = 3
    ) -> list[list[str]]:
        """Find paths between two nodes."""

    @abstractmethod
    def get_graph_stats(self) -> dict[str, Any]:
        """Get statistics about the graph."""

    @abstractmethod
    def export_graph(self) -> dict[str, list[dict[str, Any]]]:
        """Export the entire graph for visualization."""

    def add_node_interface(self, node_id: str, data: NodeData) -> None:
        """Add a node using the new interface format."""
        legacy_node = Node(
            id=node_id,
            label=data.label,
            type=data.node_type,
            properties=data.metadata or {},
        )
        self.add_node(legacy_node)

    def add_edge_interface(self, edge_id: str, data: EdgeData) -> None:
        """Add an edge using the new interface format."""
        legacy_edge = Edge(
            source_id=data.source,
            target_id=data.target,
            relationship=data.relation,
            properties={"weight": data.weight, "confidence": data.confidence},
        )
        self.add_edge(legacy_edge)

    def get_neighbors_interface(self, node_id: str) -> Iterator[tuple[str, EdgeData]]:
        """Get neighbors using the new interface format."""
        legacy_neighbors = self.get_neighbors(node_id, depth=1)
        for neighbor_id, edge_data in legacy_neighbors.items():
            if isinstance(edge_data, dict):
                yield (
                    neighbor_id,
                    EdgeData(
                        source=node_id,
                        target=neighbor_id,
                        relation=edge_data.get("relationship", "related"),
                        confidence=edge_data.get("confidence", 0.5),
                        weight=edge_data.get("weight", 1.0),
                    ),
                )

    def search_nodes_interface(self, query: str, limit: int = 10) -> Iterator[NodeData]:
        """Search nodes using the new interface format."""
        return iter([])

    def shortest_path_interface(
        self, source_id: str, target_id: str
    ) -> list[str] | None:
        """Find shortest path using the new interface format."""
        paths = self.find_path(source_id, target_id, max_depth=3)
        return paths[0] if paths else None

    def get_stats_interface(self) -> KnowledgeGraphStats:
        """Get statistics using the new interface format."""
        stats = self.get_graph_stats()
        return KnowledgeGraphStats(
            node_count=stats.get("node_count", 0),
            edge_count=stats.get("edge_count", 0),
            node_types=stats.get("node_types", {}),
            relation_types=stats.get("relation_types", {}),
        )

    def save_interface(self, path: str) -> None:
        """Save using the new interface format."""
        exported = self.export_graph()
        Path(path).write_text(str(exported))

    def load_interface(self, path: str) -> None:
        """Load using the new interface format."""
        raise NotImplementedError("Load method must be implemented by subclass")
