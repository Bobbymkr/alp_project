"""
Learning Processor - The Core Ingestion Engine.

Coordinates the entire knowledge ingestion pipeline:
1. Document Tree Building
2. Vector Embeddings (ChromaDB)
3. Fact Extraction (GraphNeo4j / GraphNetworkX)

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

import logging
from typing import Any, Dict, List

from src.chat.generator import create_generator
from src.learning.fact_extractor import FactExtractor
from src.learning.graph_neo4j import GraphNeo4j
from src.learning.graph_networkx import GraphNetworkX
from src.retriever.document_tree_builder import DocumentTreeBuilder
from src.retriever.vector_store import VectorStore


class LearningProcessor:
    """Orchestrates document ingestion into Vector + Graph databases."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        # 1. Initialize Generator (for Fact Extraction)
        self.generator = create_generator(config, logger)
        if not self.generator.initialize():
            self.logger.error("Failed to initialize generator for fact extraction.")
            
        # 2. Initialize Graph Provider
        provider_name = config.get("knowledge_graph", {}).get("provider", "neo4j").lower()
        if provider_name == "networkx":
            self.kg = GraphNetworkX(config, logger)
        else:
            self.kg = GraphNeo4j(config, logger)
            
        if not self.kg.connect():
            self.logger.warning(f"Graph provider {provider_name} failed to connect. Facts will not be saved.")
            
        # 3. Initialize Components
        self.fact_extractor = FactExtractor(self.generator, self.logger)
        self.tree_builder = DocumentTreeBuilder(self.kg, self.logger)

    def process_document(self, filepath: str, chunks: List[Dict[str, Any]]) -> bool:
        """
        Process a complete document's chunks into the knowledge systems.
        
        Args:
            filepath: The source file path.
            chunks: List of document chunks with 'content' and 'metadata'.
        """
        self.logger.info(f"Processing document {filepath} with {len(chunks)} chunks.")
        
        if not chunks:
            return True

        # [Pipeline Stage 1] Structural Graph (Document Tree)
        if self.kg.is_connected():
            self.logger.info("Building Document Tree in Knowledge Graph...")
            self.tree_builder.build_tree(chunks, filepath)
        
        # [Pipeline Stage 2] Semantic Graph (Fact Extraction)
        if self.kg.is_connected():
            self.logger.info("Extracting Facts for Knowledge Graph...")
            for i, chunk in enumerate(chunks):
                content = chunk.get("content", "")
                metadata = chunk.get("metadata", {})
                
                # Link fact to specific chunk
                metadata["source_chunk_index"] = i
                
                # Extract facts
                facts = self.fact_extractor.extract_facts(content, metadata)
                
                # Insert Nodes
                for node in facts.get("nodes", []):
                    self.kg.add_node(node)
                    
                # Insert Edges
                for edge in facts.get("edges", []):
                    self.kg.add_edge(edge)
                    
            # Ensure the in-memory fallback graph immediately writes to knowledge_graph.json
            self.logger.info("Facts extracted. Flushing graph to persistent storage.")
            self.kg.disconnect()
                    
        # [Pipeline Stage 3] Vector Embeddings 
        # Note: Handled natively by existing chroma_client logic in ingestion scripts,
        # but this is where it conceptually belongs. 
        # (Future optimization: pass VectorStore instance here to centralize ingestion)
        
        self.logger.info(f"Finished processing document: {filepath}")
        return True
