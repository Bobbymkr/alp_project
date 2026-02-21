"""
Graph Migration Script for ALP.

Provides utilities for moving Knowledge Graph data between 
NetworkX (local JSON) and Neo4j (production DB). Useful for
testing or upgrading environments.

Author: Sam (Infrastructure)
Phase: 8 — Integration & Polish
"""

import argparse
import json
import logging
import os
import sys

# Ensure src modules can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.learning.graph_neo4j import GraphNeo4j
from src.utils.logger import LogManager


def migrate_networkx_to_neo4j(nx_path: str, neo4j_uri: str, neo4j_user: str, neo4j_pass: str):
    """Parses a NetworkX JSON dump and pushes nodes/edges to Neo4j."""
    logger = logging.getLogger("migration")
    
    if not os.path.exists(nx_path):
        logger.error(f"Source file not found: {nx_path}")
        return False
        
    logger.info(f"Loading NetworkX data from {nx_path}")
    
    try:
        with open(nx_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        nodes = data.get("nodes", [])
        edges = data.get("links", [])
        
        logger.info(f"Found {len(nodes)} nodes and {len(edges)} edges. Connecting to Neo4j...")
        
        # We construct a mock config to instantiate the provider
        config = {
            "knowledge_graph": {
                "uri": neo4j_uri,
                "user": neo4j_user,
                "password": neo4j_pass
            }
        }
        
        neo_provider = GraphNeo4j(config, logger)
        if not neo_provider.is_connected():
            logger.error("Failed to connect to Neo4j. Migration aborted.")
            return False
            
        logger.info("Connection stable. Beginning Node insert...")
        
        # Insert Nodes
        for idx, node in enumerate(nodes):
            node_id = node.get("id")
            metadata = node.copy()
            label = metadata.pop("label", "Concept")
            # Remove internal visual/graph layout properties if they exist
            metadata.pop("id", None) 
            
            neo_provider.insert_node(node_id=node_id, label=label, properties=metadata)
            if idx % 100 == 0 and idx > 0:
                logger.info(f"Inserted {idx} nodes...")
                
        logger.info("Beginning Edge insert...")
        
        # Insert Edges
        for idx, edge in enumerate(edges):
            source = edge.get("source")
            target = edge.get("target")
            metadata = edge.copy()
            rel_type = metadata.pop("type", "RELATED_TO")
            metadata.pop("source", None)
            metadata.pop("target", None)
            
            neo_provider.insert_edge(
                source_id=source,
                target_id=target,
                relationship_type=rel_type,
                properties=metadata
            )
            if idx % 100 == 0 and idx > 0:
                logger.info(f"Inserted {idx} edges...")
                
        logger.info("Migration Complete!")
        return True
        
    except Exception as e:
        logger.error(f"Migration Failed: {e}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate local NetworkX graphs into Neo4j.")
    parser.add_argument("--source", type=str, required=True, help="Path to NetworkX JSON file (e.g., ./data/knowledge_graph.json)")
    parser.add_argument("--uri", type=str, default="bolt://localhost:7687", help="Neo4j URI")
    parser.add_argument("--user", type=str, default="neo4j", help="Neo4j Username")
    parser.add_argument("--password", type=str, required=True, help="Neo4j Password")
    
    args = parser.parse_args()
    
    # Quick logger setup
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    migrate_networkx_to_neo4j(args.source, args.uri, args.user, args.password)
