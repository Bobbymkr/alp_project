"""
NetworkX implementation of the Knowledge Graph Provider.

This is the lightweight, in-memory fallback provider.
It uses NetworkX to store nodes and edges and can persist
to a JSON or GraphML file locally.

This class implements ABCKnowledgeGraphProvider for swappable backend support
while maintaining backward compatibility with the legacy KnowledgeGraphProvider.

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
Updated: 27 April 2026 - Added ABCKnowledgeGraphProvider implementation
"""

import json
import logging
import os
from typing import Any, Dict, Iterator, List, Optional

import networkx as nx

from src.interfaces.knowledge_graph import EdgeData, KnowledgeGraphStats, NodeData
from src.learning.graph_contracts import Edge, KnowledgeGraphProvider, Node


class GraphNetworkX(KnowledgeGraphProvider):
    """NetworkX implementation of KnowledgeGraphProvider.

    This class maintains backward compatibility with the legacy interface.
    For the new ABCKnowledgeGraphProvider interface, consumers can use
    the get_interface() method to get a compatible view.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.graph = nx.DiGraph()

        # Path to persist the graph
        data_dir = self.config.get("paths", {}).get("data_dir", "data")
        self.persist_path = os.path.join(data_dir, "knowledge_graph.json")
        self._connected = False

    def connect(self) -> bool:
        """Initialize the graph, optionally loading from disk."""
        try:
            if os.path.exists(self.persist_path):
                self._load_from_disk()
                self.logger.info(
                    f"Loaded NetworkX graph from {self.persist_path} with {self.graph.number_of_nodes()} nodes."
                )
            else:
                self.logger.info("Initialized new empty NetworkX graph.")

            self._connected = True
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize NetworkX graph: {e}")
            return False

    def disconnect(self) -> None:
        """Save the graph to disk and clear from memory."""
        if self._connected:
            self._save_to_disk()
            self._connected = False
            self.logger.info(f"Saved NetworkX graph to {self.persist_path}.")

    def is_connected(self) -> bool:
        return self._connected

    def clear(self) -> None:
        """Clear the graph from memory and disk."""
        self.graph.clear()
        if os.path.exists(self.persist_path):
            try:
                os.remove(self.persist_path)
            except OSError as e:
                self.logger.error(f"Error removing graph file: {e}")

        self.logger.info("Cleared NetworkX graph.")

    def add_node(self, node: Node) -> bool:
        """Add or update a node."""
        if not self._connected:
            return False

        try:
            self.graph.add_node(
                node.id, label=node.label, type=node.type, **node.properties
            )
            # We don't save to disk on every single add for performance,
            # save should be handled periodically or on disconnect
            return True
        except Exception as e:
            self.logger.error(f"Error adding node {node.id}: {e}")
            return False

    def get_node(self, node_id: str) -> Optional[Node]:
        """Retrieve a node by ID."""
        if not self._connected or not self.graph.has_node(node_id):
            return None

        try:
            data = self.graph.nodes[node_id]
            # Extract core fields, the rest goes into properties
            label = data.pop("label", node_id)
            node_type = data.pop("type", "Unknown")

            return Node(id=node_id, label=label, type=node_type, properties=data)
        except Exception as e:
            self.logger.error(f"Error retrieving node {node_id}: {e}")
            return None

    def delete_node(self, node_id: str) -> bool:
        """Delete a node and its edges."""
        if not self._connected or not self.graph.has_node(node_id):
            return False

        try:
            self.graph.remove_node(node_id)
            return True
        except Exception as e:
            self.logger.error(f"Error deleting node {node_id}: {e}")
            return False

    def add_edge(self, edge: Edge) -> bool:
        """Add or update an edge."""
        if not self._connected:
            return False

        # Ensure nodes exist
        if not self.graph.has_node(edge.source_id):
            self.logger.warning(
                f"Adding source node {edge.source_id} implicitly for edge."
            )
            self.graph.add_node(edge.source_id, label=edge.source_id, type="Unknown")

        if not self.graph.has_node(edge.target_id):
            self.logger.warning(
                f"Adding target node {edge.target_id} implicitly for edge."
            )
            self.graph.add_node(edge.target_id, label=edge.target_id, type="Unknown")

        try:
            self.graph.add_edge(
                edge.source_id,
                edge.target_id,
                relationship=edge.relationship,
                **edge.properties,
            )
            return True
        except Exception as e:
            self.logger.error(
                f"Error adding edge {edge.source_id}->{edge.target_id}: {e}"
            )
            return False

    def get_edges(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship: Optional[str] = None,
    ) -> List[Edge]:
        """Find edges matching given criteria."""
        if not self._connected:
            return []

        edges = []
        try:
            if source_id and target_id:
                # Get specific edge(s) between two nodes
                if self.graph.has_edge(source_id, target_id):
                    edge_data = self.graph.get_edge_data(source_id, target_id)
                    rel = edge_data.pop("relationship", "RELATED_TO")

                    if not relationship or rel == relationship:
                        edges.append(
                            Edge(
                                source_id=source_id,
                                target_id=target_id,
                                relationship=rel,
                                properties=edge_data,
                            )
                        )
            elif source_id:
                # Get all outgoing edges from source
                if self.graph.has_node(source_id):
                    for _, t, data in self.graph.out_edges(source_id, data=True):
                        rel = data.copy().pop("relationship", "RELATED_TO")
                        if not relationship or rel == relationship:
                            edges.append(
                                Edge(
                                    source_id=source_id,
                                    target_id=t,
                                    relationship=rel,
                                    properties={
                                        k: v
                                        for k, v in data.items()
                                        if k != "relationship"
                                    },
                                )
                            )
            elif target_id:
                # Get all incoming edges to target
                if self.graph.has_node(target_id):
                    for s, _, data in self.graph.in_edges(target_id, data=True):
                        rel = data.copy().pop("relationship", "RELATED_TO")
                        if not relationship or rel == relationship:
                            edges.append(
                                Edge(
                                    source_id=s,
                                    target_id=target_id,
                                    relationship=rel,
                                    properties={
                                        k: v
                                        for k, v in data.items()
                                        if k != "relationship"
                                    },
                                )
                            )
            else:
                # If only relationship is provided, we must iterate over all edges
                for u, v, data in self.graph.edges(data=True):
                    rel = data.copy().pop("relationship", "RELATED_TO")
                    if rel == relationship:
                        edges.append(
                            Edge(
                                source_id=u,
                                target_id=v,
                                relationship=rel,
                                properties={
                                    k: v for k, v in data.items() if k != "relationship"
                                },
                            )
                        )

            return edges
        except Exception as e:
            self.logger.error(f"Error getting edges: {e}")
            return []

    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        """Delete an edge if it matches the relationship."""
        if not self._connected or not self.graph.has_edge(source_id, target_id):
            return False

        try:
            edge_data = self.graph.get_edge_data(source_id, target_id)
            if edge_data.get("relationship", "RELATED_TO") == relationship:
                self.graph.remove_edge(source_id, target_id)
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error deleting edge {source_id}->{target_id}: {e}")
            return False

    def get_neighbors(self, node_id: str, depth: int = 1) -> Dict[str, Any]:
        """Get neighbors up to a given depth via BFS."""
        if not self._connected or not self.graph.has_node(node_id):
            return {}

        try:
            # We'll use NetworkX ego_graph which extracts the neighborhood
            ego = nx.ego_graph(self.graph, node_id, radius=depth)

            # Format as basic node/link structure
            nodes = [{"id": n, **d} for n, d in ego.nodes(data=True)]
            links = [
                {"source": u, "target": v, **d} for u, v, d in ego.edges(data=True)
            ]

            return {"nodes": nodes, "links": links}
        except Exception as e:
            self.logger.error(f"Error getting neighbors for {node_id}: {e}")
            return {}

    def find_path(
        self, start_node_id: str, end_node_id: str, max_depth: int = 3
    ) -> List[List[str]]:
        """Find simple paths between two nodes up to max_depth."""
        if (
            not self._connected
            or not self.graph.has_node(start_node_id)
            or not self.graph.has_node(end_node_id)
        ):
            return []

        try:
            # nx.all_simple_paths cutoff expects maximum length, which correlates to depth
            paths = list(
                nx.all_simple_paths(
                    self.graph,
                    source=start_node_id,
                    target=end_node_id,
                    cutoff=max_depth,
                )
            )
            return paths
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            self.logger.error(
                f"Error finding paths between {start_node_id} and {end_node_id}: {e}"
            )
            return []

    def get_graph_stats(self) -> Dict[str, Any]:
        """Get nodes and edges count."""
        if not self._connected:
            return {"connected": False, "nodes": 0, "edges": 0}

        return {
            "connected": True,
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "density": (
                nx.density(self.graph) if self.graph.number_of_nodes() > 1 else 0
            ),
        }

    def export_graph(self) -> Dict[str, List[Dict[str, Any]]]:
        """Export all nodes and edges for frontend visualization."""
        if not self._connected:
            return {"nodes": [], "links": []}

        try:
            nodes = [{"id": n, **d} for n, d in self.graph.nodes(data=True)]
            links = [
                {"source": u, "target": v, **d}
                for u, v, d in self.graph.edges(data=True)
            ]
            # Ensure 'name' or 'label' exists for 3d-force-graph mapping
            for node in nodes:
                # Force basic python types
                node["id"] = str(node["id"])
                if "name" not in node and "label" in node:
                    node["name"] = str(node["label"])

            for link in links:
                link["source"] = str(link["source"])
                link["target"] = str(link["target"])

            return {"nodes": nodes, "links": links}
        except Exception as e:
            self.logger.error(f"Error exporting NetworkX graph: {e}")
            import traceback

            self.logger.error(traceback.format_exc())
            return {"nodes": [], "links": []}

    # Internal persistence methods

    def _save_to_disk(self) -> None:
        """Convert NetworkX graph to node-link JSON format and save."""
        os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
        try:
            # We must aggressively clean the graph data before dumping
            data = nx.node_link_data(self.graph)

            # Helper to recursively convert un-serializable types to strings
            def sterilize_data(obj):
                if isinstance(obj, dict):
                    return {str(k): sterilize_data(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [sterilize_data(item) for item in obj]
                elif isinstance(obj, (int, float, str, bool, type(None))):
                    return obj
                else:
                    return str(obj)

            safe_data = sterilize_data(data)

            with open(self.persist_path, "w", encoding="utf-8") as f:
                json.dump(safe_data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save NetworkX graph to disk: {e}")
            import traceback

            self.logger.error(traceback.format_exc())

    def _load_from_disk(self) -> None:
        """Load NetworkX graph from node-link JSON format."""
        try:
            with open(self.persist_path, encoding="utf-8") as f:
                data = json.load(f)
            self.graph = nx.node_link_graph(data)
        except Exception as e:
            self.logger.error(f"Failed to load NetworkX graph from disk: {e}")
            self.graph = nx.DiGraph()  # Reset to empty heavily favored

    # Backward compatibility: Provide access to interface-compatible methods
    # via adapter pattern for consumers that need ABCKnowledgeGraphProvider

    def get_interface(self) -> "GraphNetworkXInterfaceAdapter":
        """Return an adapter that provides ABCKnowledgeGraphProvider interface."""
        return GraphNetworkXInterfaceAdapter(self)


class GraphNetworkXInterfaceAdapter:
    """Adapter to provide ABCKnowledgeGraphProvider interface for GraphNetworkX.

    This adapter wraps a GraphNetworkX instance and provides the
    ABCKnowledgeGraphProvider interface methods by delegating to
    the underlying legacy methods.
    """

    def __init__(self, underlying: GraphNetworkX) -> None:
        self._underlying = underlying

    def add_node(self, node_id: str, data: NodeData) -> None:
        """Add a node using the new interface format."""
        legacy_node = Node(
            id=node_id,
            label=data.label,
            type=data.node_type,
            properties=data.metadata or {},
        )
        self._underlying.add_node(legacy_node)

    def add_edge(self, edge_id: str, data: EdgeData) -> None:
        """Add an edge using the new interface format."""
        legacy_edge = Edge(
            source_id=data.source,
            target_id=data.target,
            relationship=data.relation,
            properties={"weight": data.weight, "confidence": data.confidence},
        )
        self._underlying.add_edge(legacy_edge)

    def get_node(self, node_id: str) -> NodeData | None:
        """Retrieve a node by ID using the new interface format."""
        legacy_node = self._underlying.get_node(node_id)
        if legacy_node is None:
            return None
        return NodeData(
            label=legacy_node.label,
            node_type=legacy_node.type,
            source_file=None,
            source_location=None,
            metadata=legacy_node.properties,
        )

    def get_neighbors(self, node_id: str) -> Iterator[tuple[str, EdgeData]]:
        """Get all neighbors using the new interface format."""
        if not self._underlying.is_connected() or not self._underlying.graph.has_node(
            node_id
        ):
            return iter([])
        try:
            for neighbor in self._underlying.graph.neighbors(node_id):
                edge_data = self._underlying.graph.get_edge_data(node_id, neighbor)
                yield (
                    neighbor,
                    EdgeData(
                        source=node_id,
                        target=neighbor,
                        relation=(
                            edge_data.get("relationship", "related")
                            if edge_data
                            else "related"
                        ),
                        confidence=(
                            edge_data.get("confidence", 0.5) if edge_data else 0.5
                        ),
                        weight=edge_data.get("weight", 1.0) if edge_data else 1.0,
                    ),
                )
        except Exception:
            return iter([])

    def search_nodes(self, query: str, limit: int = 10) -> Iterator[NodeData]:
        """Search nodes by label using the new interface format."""
        if not self._underlying.is_connected():
            return iter([])
        query_lower = query.lower()
        count = 0
        for node_id, data in self._underlying.graph.nodes(data=True):
            if count >= limit:
                break
            label = data.get("label", "").lower()
            if query_lower in label:
                yield NodeData(
                    label=data.get("label", node_id),
                    node_type=data.get("type", "Unknown"),
                    source_file=None,
                    source_location=None,
                    metadata={
                        k: v for k, v in data.items() if k not in ("label", "type")
                    },
                )
                count += 1

    def iter_nodes(self) -> Iterator[tuple[str, NodeData]]:
        """Iterate through all nodes using the new interface format."""
        if not self._underlying.is_connected():
            return iter([])
        for node_id, data in self._underlying.graph.nodes(data=True):
            yield str(node_id), NodeData(
                label=data.get("label", node_id),
                node_type=data.get("type", "Unknown"),
                source_file=None,
                source_location=None,
                metadata={
                    k: str(v) for k, v in data.items() if k not in ("label", "type")
                }
                or None,
            )

    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        """Find the shortest path using the new interface format."""
        return (
            self._underlying.find_path(source_id, target_id, max_depth=3)[0]
            if self._underlying.find_path(source_id, target_id, max_depth=3)
            else None
        )

    def get_stats(self) -> KnowledgeGraphStats:
        """Get statistics using the new interface format."""
        stats = self._underlying.get_graph_stats()
        node_types: dict[str, int] = {}
        for _, data in self._underlying.graph.nodes(data=True):
            node_type = data.get("type", "Unknown")
            node_types[node_type] = node_types.get(node_type, 0) + 1
        return KnowledgeGraphStats(
            node_count=stats.get("nodes", 0),
            edge_count=stats.get("edges", 0),
            node_types=node_types,
            relation_types={},
        )

    def save(self, path: str) -> None:
        """Save the graph to disk using the new interface format."""
        self._underlying._save_to_disk()

    def load(self, path: str) -> None:
        """Load the graph from disk using the new interface format."""
        self._underlying._load_from_disk()

    def clear(self) -> None:
        """Clear the graph using the new interface format."""
        self._underlying.clear()
