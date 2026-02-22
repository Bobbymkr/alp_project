"""
NetworkX implementation of the Knowledge Graph Provider.

This is the lightweight, in-memory fallback provider.
It uses NetworkX to store nodes and edges and can persist
to a JSON or GraphML file locally.

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

import networkx as nx

from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


class GraphNetworkX(KnowledgeGraphProvider):
    """NetworkX implementation of KnowledgeGraphProvider."""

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
                self.logger.info(f"Loaded NetworkX graph from {self.persist_path} with {self.graph.number_of_nodes()} nodes.")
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
                node.id, 
                label=node.label, 
                type=node.type, 
                **node.properties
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
            self.logger.warning(f"Adding source node {edge.source_id} implicitly for edge.")
            self.graph.add_node(edge.source_id, label=edge.source_id, type="Unknown")
            
        if not self.graph.has_node(edge.target_id):
            self.logger.warning(f"Adding target node {edge.target_id} implicitly for edge.")
            self.graph.add_node(edge.target_id, label=edge.target_id, type="Unknown")
            
        try:
            self.graph.add_edge(
                edge.source_id, 
                edge.target_id, 
                relationship=edge.relationship,
                **edge.properties
            )
            return True
        except Exception as e:
            self.logger.error(f"Error adding edge {edge.source_id}->{edge.target_id}: {e}")
            return False

    def get_edges(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship: Optional[str] = None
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
                        edges.append(Edge(
                            source_id=source_id, 
                            target_id=target_id, 
                            relationship=rel, 
                            properties=edge_data
                        ))
            elif source_id:
                # Get all outgoing edges from source
                if self.graph.has_node(source_id):
                    for _, t, data in self.graph.out_edges(source_id, data=True):
                        rel = data.copy().pop("relationship", "RELATED_TO")
                        if not relationship or rel == relationship:
                            edges.append(Edge(
                                source_id=source_id, 
                                target_id=t, 
                                relationship=rel, 
                                properties={k: v for k, v in data.items() if k != "relationship"}
                            ))
            elif target_id:
                # Get all incoming edges to target
                if self.graph.has_node(target_id):
                    for s, _, data in self.graph.in_edges(target_id, data=True):
                        rel = data.copy().pop("relationship", "RELATED_TO")
                        if not relationship or rel == relationship:
                            edges.append(Edge(
                                source_id=s, 
                                target_id=target_id, 
                                relationship=rel, 
                                properties={k: v for k, v in data.items() if k != "relationship"}
                            ))
            else:
                # If only relationship is provided, we must iterate over all edges
                for u, v, data in self.graph.edges(data=True):
                    rel = data.copy().pop("relationship", "RELATED_TO")
                    if rel == relationship:
                        edges.append(Edge(
                            source_id=u, 
                            target_id=v, 
                            relationship=rel, 
                            properties={k: v for k, v in data.items() if k != "relationship"}
                        ))
                        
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
            links = [{"source": u, "target": v, **d} for u, v, d in ego.edges(data=True)]
            
            return {"nodes": nodes, "links": links}
        except Exception as e:
            self.logger.error(f"Error getting neighbors for {node_id}: {e}")
            return {}

    def find_path(self, start_node_id: str, end_node_id: str, max_depth: int = 3) -> List[List[str]]:
        """Find simple paths between two nodes up to max_depth."""
        if not self._connected or not self.graph.has_node(start_node_id) or not self.graph.has_node(end_node_id):
            return []
            
        try:
            # nx.all_simple_paths cutoff expects maximum length, which correlates to depth
            paths = list(nx.all_simple_paths(self.graph, source=start_node_id, target=end_node_id, cutoff=max_depth))
            return paths
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            self.logger.error(f"Error finding paths between {start_node_id} and {end_node_id}: {e}")
            return []

    def get_graph_stats(self) -> Dict[str, Any]:
        """Get nodes and edges count."""
        if not self._connected:
            return {"connected": False, "nodes": 0, "edges": 0}
            
        return {
            "connected": True,
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "density": nx.density(self.graph) if self.graph.number_of_nodes() > 1 else 0
        }

    def export_graph(self) -> Dict[str, List[Dict[str, Any]]]:
        """Export all nodes and edges for frontend visualization."""
        if not self._connected:
            return {"nodes": [], "links": []}
            
        try:
            nodes = [{"id": n, **d} for n, d in self.graph.nodes(data=True)]
            links = [{"source": u, "target": v, **d} for u, v, d in self.graph.edges(data=True)]
            # Ensure 'name' or 'label' exists for 3d-force-graph mapping
            for node in nodes:
                # Force basic python types
                node['id'] = str(node['id'])
                if 'name' not in node and 'label' in node:
                    node['name'] = str(node['label'])
            
            for link in links:
                link['source'] = str(link['source'])
                link['target'] = str(link['target'])
                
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
            with open(self.persist_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.graph = nx.node_link_graph(data)
        except Exception as e:
            self.logger.error(f"Failed to load NetworkX graph from disk: {e}")
            self.graph = nx.DiGraph() # Reset to empty heavily favored
