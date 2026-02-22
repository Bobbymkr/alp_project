"""
Neo4j implementation of the Knowledge Graph Provider.

This is the PRIMARY production provider.
It connects to a local or remote Neo4j database to store
and query nodes and edges with Cypher.

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

import logging
from typing import Any, Dict, List, Optional

try:
    from neo4j import GraphDatabase, exceptions as neo4j_exceptions
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False

from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


class GraphNeo4j(KnowledgeGraphProvider):
    """Neo4j implementation of KnowledgeGraphProvider."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.driver = None
        self._connected = False
        
        # Connection details
        neo4j_config = self.config.get("knowledge_graph", {})
        self.uri = neo4j_config.get("neo4j_uri", "bolt://localhost:7687")
        self.user = neo4j_config.get("neo4j_user", "neo4j")
        self.password = neo4j_config.get("neo4j_password", "password")
        self.database = neo4j_config.get("neo4j_database", "neo4j")

    def connect(self) -> bool:
        """Establish connection to Neo4j database."""
        if not NEO4J_AVAILABLE:
            self.logger.error("neo4j python driver is not installed.")
            return False
            
        try:
            self.driver = GraphDatabase.driver(
                self.uri, 
                auth=(self.user, self.password)
            )
            # Verify connectivity
            self.driver.verify_connectivity()
            
            # Create constraints (id uniqueness)
            self._create_constraints()
            
            self._connected = True
            self.logger.info(f"Connected to Neo4j at {self.uri}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to Neo4j: {e}")
            if self.driver:
                self.driver.close()
                self.driver = None
            return False

    def disconnect(self) -> None:
        """Close connection to Neo4j."""
        if self.driver:
            self.driver.close()
            self.driver = None
            self._connected = False
            self.logger.info("Disconnected from Neo4j.")

    def is_connected(self) -> bool:
        return self._connected

    def clear(self) -> None:
        """Delete all nodes and relationships (DANGER)."""
        if not self._connected:
            return
            
        def _clear_tx(tx):
            tx.run("MATCH (n) DETACH DELETE n")
            
        try:
            with self.driver.session(database=self.database) as session:
                session.execute_write(_clear_tx)
            self.logger.warning("Cleared all data from Neo4j database.")
        except Exception as e:
            self.logger.error(f"Failed to clear Neo4j database: {e}")

    def add_node(self, node: Node) -> bool:
        """Merge a node into Neo4j (Create or Update)."""
        if not self._connected:
            return False
            
        # We dynamically label nodes with their 'type', plus a base 'Entity' label
        # Example: (n:Entity:Concept {id: "AI", label: "Artificial Intelligence"})
        node_label = node.type.strip().capitalize() if node.type else "Entity"
        safe_labels = f"Entity:{node_label}"
        
        query = f"""
        MERGE (n:{safe_labels} {{id: $id}})
        SET n.label = $label, n += $properties
        RETURN n
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                session.run(query, id=node.id, label=node.label, properties=node.properties)
            return True
        except Exception as e:
            self.logger.error(f"Failed to add node {node.id} to Neo4j: {e}")
            return False

    def get_node(self, node_id: str) -> Optional[Node]:
        """Retrieve a node by its string ID."""
        if not self._connected:
            return None
            
        query = """
        MATCH (n:Entity {id: $id})
        RETURN n, labels(n) AS node_labels
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(query, id=node_id).single()
                
            if result:
                n = result["n"]
                labels = result["node_labels"]
                
                # Filter out 'Entity' to find the specific type
                types = [l for l in labels if l != "Entity"]
                type_label = types[0] if types else "Entity"
                
                props = dict(n.items())
                label = props.pop("label", node_id)
                node_id_val = props.pop("id", node_id)
                
                return Node(
                    id=node_id_val,
                    label=label,
                    type=type_label,
                    properties=props
                )
            return None
        except Exception as e:
            self.logger.error(f"Failed to get node {node_id} from Neo4j: {e}")
            return None

    def delete_node(self, node_id: str) -> bool:
        """Delete a node and its relationships."""
        if not self._connected:
            return False
            
        query = """
        MATCH (n:Entity {id: $id})
        DETACH DELETE n
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                session.run(query, id=node_id)
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete node {node_id}: {e}")
            return False

    def add_edge(self, edge: Edge) -> bool:
        """Merge a relationship between two nodes."""
        if not self._connected:
            return False
            
        # Neo4j relationship types must be uppercase, alphanumeric + underscores
        safe_rel = edge.relationship.strip().upper().replace(" ", "_").replace("-", "_")
        if not safe_rel:
            safe_rel = "RELATED_TO"
            
        query = f"""
        MATCH (s:Entity {{id: $source_id}})
        MATCH (t:Entity {{id: $target_id}})
        MERGE (s)-[r:{safe_rel}]->(t)
        SET r += $properties
        RETURN r
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(
                    query, 
                    source_id=edge.source_id, 
                    target_id=edge.target_id, 
                    properties=edge.properties
                )
                
                # Check if edge was actually created (nodes might be missing)
                if not result.single():
                    self.logger.warning(
                        f"Failed to create edge {safe_rel} between {edge.source_id} and {edge.target_id}. "
                         "Are you sure both nodes exist?"
                    )
                    # Implicit node creation strategy
                    self._create_missing_nodes(edge.source_id, edge.target_id)
                    # Retry
                    session.run(
                        query, 
                        source_id=edge.source_id, 
                        target_id=edge.target_id, 
                        properties=edge.properties
                    )
            return True
        except Exception as e:
            self.logger.error(f"Failed to add edge {edge.source_id}->{edge.target_id}: {e}")
            return False

    def get_edges(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship: Optional[str] = None
    ) -> List[Edge]:
        """Query edges based on criteria."""
        if not self._connected:
            return []
            
        # Build dynamic MATCH clause
        match_s = f"(s:Entity {{id: '{source_id}'}})" if source_id else "(s:Entity)"
        match_t = f"(t:Entity {{id: '{target_id}'}})" if target_id else "(t:Entity)"
        
        safe_rel = f":{relationship.upper()}" if relationship else ""
        match_r = f"-[r{safe_rel}]->"
        
        query = f"""
        MATCH {match_s}{match_r}{match_t}
        RETURN s.id AS source_id, t.id AS target_id, type(r) AS rel_type, properties(r) AS props
        """
        
        edges = []
        try:
            with self.driver.session(database=self.database) as session:
                results = session.run(query)
                for record in results:
                    edges.append(Edge(
                        source_id=record["source_id"],
                        target_id=record["target_id"],
                        relationship=record["rel_type"],
                        properties=dict(record["props"])
                    ))
            return edges
        except Exception as e:
            self.logger.error(f"Failed to get edges: {e}")
            return []

    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        """Delete specific relationship type between two nodes."""
        if not self._connected:
            return False
            
        safe_rel = relationship.upper()
        query = f"""
        MATCH (s:Entity {{id: $source_id}})-[r:{safe_rel}]->(t:Entity {{id: $target_id}})
        DELETE r
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                session.run(query, source_id=source_id, target_id=target_id)
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete edge: {e}")
            return False

    def get_neighbors(self, node_id: str, depth: int = 1) -> Dict[str, Any]:
        """Get 1-hop or N-hop neighbors."""
        if not self._connected:
            return {}
            
        # For simplicity, returning 1-hop outgoing/incoming edges as lists
        # Cypher for variable length paths: "-[*1..{depth}]-"
        path_len = f"1..{depth}" if depth > 1 else "1"
        
        query = f"""
        MATCH p=(n:Entity {{id: $id}})-[*transitive {path_len}]-(m:Entity)
        RETURN nodes(p) AS path_nodes, relationships(p) AS path_rels
        """
        # Note: Depending on neo4j version, variable length paths syntax varies.
        # Fallback to standard 1-hop if depth=1:
        if depth == 1:
            query = """
            MATCH (n:Entity {id: $id})-[r]-(m:Entity)
            RETURN 
                startNode(r).id AS source, 
                endNode(r).id AS target, 
                type(r) AS rel_type, 
                properties(r) AS rel_props,
                m.id AS neighbor_id,
                m.label AS neighbor_label,
                labels(m) AS neighbor_type
            """
            
        try:
            nodes_set = {}
            links_list = []
            
            with self.driver.session(database=self.database) as session:
                results = session.run(query, id=node_id)
                for record in results:
                    if depth == 1:
                        # Process simpler 1-hop results
                        nid = record["neighbor_id"]
                        if nid not in nodes_set:
                            types = [l for l in record["neighbor_type"] if l != "Entity"]
                            ntype = types[0] if types else "Entity"
                            nodes_set[nid] = {
                                "id": nid, 
                                "label": record["neighbor_label"], 
                                "type": ntype
                            }
                            
                        links_list.append({
                            "source": record["source"],
                            "target": record["target"],
                            "relationship": record["rel_type"],
                            **dict(record["rel_props"])
                        })
                        
            return {
                "nodes": list(nodes_set.values()),
                "links": links_list
            }
                
        except Exception as e:
            self.logger.error(f"Failed to get neighbors for {node_id}: {e}")
            return {}

    def find_path(self, start_node_id: str, end_node_id: str, max_depth: int = 3) -> List[List[str]]:
        """Find paths connecting two nodes."""
        if not self._connected:
            return []
            
        query = f"""
        MATCH p = shortestPath((s:Entity {{id: $start_id}})-[*..{max_depth}]-(t:Entity {{id: $end_id}}))
        RETURN [x IN nodes(p) | x.id] AS path_ids
        """
        
        paths = []
        try:
            with self.driver.session(database=self.database) as session:
                results = session.run(query, start_id=start_node_id, end_id=end_node_id)
                for record in results:
                    paths.append(record["path_ids"])
            return paths
        except Exception as e:
            self.logger.error(f"Path finding failed: {e}")
            return []

    def get_graph_stats(self) -> Dict[str, Any]:
        """Count nodes and edges via fast queries."""
        if not self._connected:
            return {"connected": False, "nodes": 0, "edges": 0}
            
        try:
            with self.driver.session(database=self.database) as session:
                node_count = session.run("MATCH (n:Entity) RETURN count(n) AS c").single()["c"]
                edge_count = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
                
            return {
                "connected": True,
                "nodes": node_count,
                "edges": edge_count,
            }
        except Exception:
            return {"connected": True, "error": "Query failed"}

    def export_graph(self) -> Dict[str, List[Dict[str, Any]]]:
        """Export all nodes and relationships for frontend 3D visualization."""
        if not self._connected:
            return {"nodes": [], "links": []}
            
        nodes = []
        links = []
        
        try:
            with self.driver.session(database=self.database) as session:
                # 1. Fetch all nodes
                node_query = "MATCH (n:Entity) RETURN n.id AS id, n.label AS label, labels(n) AS labels, properties(n) AS props"
                node_results = session.run(node_query)
                
                for record in node_results:
                    types = [l for l in record["labels"] if l != "Entity"]
                    ntype = types[0] if types else "Entity"
                    props = dict(record["props"])
                    # Default mapping for 3d-force-graph UI
                    nodes.append({
                        "id": record["id"],
                        "name": record["label"] or record["id"],
                        "type": ntype,
                        "val": props.get("frequency", 1), # Node size scale
                        **props
                    })
                    
                # 2. Fetch all edges
                edge_query = "MATCH (s:Entity)-[r]->(t:Entity) RETURN s.id AS source, t.id AS target, type(r) AS rel, properties(r) AS props"
                edge_results = session.run(edge_query)
                
                for record in edge_results:
                    links.append({
                        "source": record["source"],
                        "target": record["target"],
                        "relationship": record["rel"],
                        **dict(record["props"])
                    })
                    
            return {"nodes": nodes, "links": links}
        except Exception as e:
            self.logger.error(f"Failed to export Neo4j graph: {e}")
            return {"nodes": [], "links": []}
            
    # Internal Helpers
    
    def _create_constraints(self):
        """Create uniqueness constraint on Entity id to speed up MERGE."""
        query = """
        CREATE CONSTRAINT entity_id_unique IF NOT EXISTS 
        FOR (e:Entity) REQUIRE e.id IS UNIQUE
        """
        try:
            with self.driver.session(database=self.database) as session:
                session.run(query)
        except Exception as e:
            # Not critical if constraints fail (e.g. Neo4j Community Edition quirks)
            self.logger.debug(f"Constraint creation output: {e}")
            
    def _create_missing_nodes(self, source_id: str, target_id: str):
        """Implicit creation of generic nodes when an edge needs them."""
        query = """
        MERGE (n:Entity {id: $id})
        ON CREATE SET n.label = $id, n.type = 'Unknown'
        """
        try:
            with self.driver.session(database=self.database) as session:
                session.run(query, id=source_id)
                session.run(query, id=target_id)
        except Exception:
            pass
