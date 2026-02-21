"""
Document Tree Builder for Hierarchical Retrieval.

Organizes documents into a tree structure (Document -> Section -> Chunk)
and inserts this structural index into the Knowledge Graph before fact extraction.

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

import hashlib
import logging
from typing import Any, Dict, List

from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


class DocumentTreeBuilder:
    """Builds a hierarchical document index in the Knowledge Graph."""

    def __init__(self, kg_provider: KnowledgeGraphProvider, logger: logging.Logger):
        self.kg = kg_provider
        self.logger = logger

    def build_tree(self, chunks: List[Dict[str, Any]], source_file: str) -> bool:
        """
        Takes raw document chunks and builds a hierarchical tree in the graph.
        Structure: DocumentNode -> SectionNode -> ChunkNode
        """
        if not self.kg.is_connected():
            self.logger.error("Knowledge Graph is not connected.")
            return False

        if not chunks:
            return True

        # Create unique ID for the Document
        doc_id = hashlib.md5(source_file.encode()).hexdigest()[:12]
        doc_node_id = f"doc_{doc_id}"
        
        # 1. Add Document Node
        doc_node = Node(
            id=doc_node_id,
            label=source_file.split("/")[-1].split("\\")[-1], # Basename
            type="Document",
            properties={"filepath": source_file, "total_chunks": len(chunks)}
        )
        self.kg.add_node(doc_node)

        # 2. Iterate through chunks and build branches
        for i, chunk in enumerate(chunks):
            metadata = chunk.get("metadata", {})
            
            # Create a Chunk Node
            chunk_node_id = f"chunk_{doc_id}_{i}"
            chunk_node = Node(
                id=chunk_node_id,
                label=f"Chunk {i+1}",
                type="Chunk",
                properties={
                    "page_number": metadata.get("page_number", 1),
                    "content": chunk.get("content", "")[:200] + "...", # Store snippet
                }
            )
            self.kg.add_node(chunk_node)
            
            # Connect Chunk to Document directly (For now, Sections skipped for simplicity unless TOC parsed)
            link_edge = Edge(
                source_id=doc_node_id,
                target_id=chunk_node_id,
                relationship="CONTAINS_CHUNK",
                properties={"index": i}
            )
            self.kg.add_edge(link_edge)

            # Sequence links: Chunk_i -> NEXT -> Chunk_i+1
            if i > 0:
                prev_chunk_id = f"chunk_{doc_id}_{i-1}"
                seq_edge = Edge(
                    source_id=prev_chunk_id,
                    target_id=chunk_node_id,
                    relationship="NEXT",
                    properties={}
                )
                self.kg.add_edge(seq_edge)

        self.logger.info(f"Built document tree in graph for {source_file} with {len(chunks)} chunks.")
        return True
