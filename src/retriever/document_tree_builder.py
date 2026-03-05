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

        # 1a. Check for Course/Collection hierarchy
        sample_meta = chunks[0].get("metadata", {})
        collection_id = sample_meta.get("collection_id")
        course_name = sample_meta.get("course_name")
        module_name = sample_meta.get("module_name")

        if collection_id and course_name:
            course_node_id = f"course_{hashlib.md5(collection_id.encode()).hexdigest()[:8]}"
            course_node = Node(
                id=course_node_id,
                label=course_name,
                type="Course",
                properties={"collection_id": collection_id}
            )
            self.kg.add_node(course_node)

            if module_name:
                module_node_id = f"module_{hashlib.md5((collection_id + module_name).encode()).hexdigest()[:8]}"
                module_node = Node(
                    id=module_node_id,
                    label=module_name,
                    type="Module",
                    properties={"module_name": module_name}
                )
                self.kg.add_node(module_node)
                
                # Link Course -> Module -> Document
                self.kg.add_edge(Edge(source_id=course_node_id, target_id=module_node_id, relationship="HAS_MODULE", properties={}))
                self.kg.add_edge(Edge(source_id=module_node_id, target_id=doc_node_id, relationship="CONTAINS_VIDEO", properties={}))
            else:
                self.kg.add_edge(Edge(source_id=course_node_id, target_id=doc_node_id, relationship="CONTAINS_VIDEO", properties={}))

        # 2. Iterate through chunks and build branches
        last_chunk_id_by_type = {}
        for i, chunk in enumerate(chunks):
            metadata = chunk.get("metadata", {})
            source_type = metadata.get("source_type", "text")
            
            # Create a Chunk Node
            chunk_node_id = f"chunk_{doc_id}_{i}"
            content = chunk.get("content", chunk.get("text", ""))
            chunk_node = Node(
                id=chunk_node_id,
                label=f"Chunk {i+1} ({source_type})",
                type="Chunk",
                properties={
                    "page_number": metadata.get("page_number", 1),
                    "source_type": source_type,
                    "content": content[:200] + "...", 
                }
            )
            self.kg.add_node(chunk_node)
            
            # Connect Chunk to Document directly
            self.kg.add_edge(Edge(
                source_id=doc_node_id,
                target_id=chunk_node_id,
                relationship=f"CONTAINS_CHUNK_{source_type.upper()}",
                properties={"index": i}
            ))

            # Sequence links within the same modality
            prev_chunk_id = last_chunk_id_by_type.get(source_type)
            if prev_chunk_id:
                self.kg.add_edge(Edge(
                    source_id=prev_chunk_id,
                    target_id=chunk_node_id,
                    relationship="NEXT",
                    properties={}
                ))
            last_chunk_id_by_type[source_type] = chunk_node_id

        self.logger.info(f"Built document tree in graph for {source_file} with {len(chunks)} chunks.")
        return True
