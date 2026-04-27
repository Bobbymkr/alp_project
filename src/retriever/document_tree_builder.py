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

from src.interfaces.factories import ensure_knowledge_graph_provider
from src.interfaces.knowledge_graph import (
    ABCKnowledgeGraphProvider,
    EdgeData,
    NodeData,
)


class DocumentTreeBuilder:
    """Builds a hierarchical document index in the Knowledge Graph."""

    def __init__(self, kg_provider: Any, logger: logging.Logger):
        self.kg: ABCKnowledgeGraphProvider = ensure_knowledge_graph_provider(
            kg_provider
        )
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
        self.kg.add_node(
            doc_node_id,
            NodeData(
                label=source_file.split("/")[-1].split("\\")[-1],
                node_type="Document",
                metadata={"filepath": source_file, "total_chunks": len(chunks)},
            ),
        )

        # 1a. Check for Course/Collection hierarchy
        sample_meta = chunks[0].get("metadata", {})
        collection_id = sample_meta.get("collection_id")
        course_name = sample_meta.get("course_name")
        module_name = sample_meta.get("module_name")

        if collection_id and course_name:
            course_node_id = f"course_{hashlib.md5(collection_id.encode()).hexdigest()[:8]}"
            self.kg.add_node(
                course_node_id,
                NodeData(
                    label=course_name,
                    node_type="Course",
                    metadata={"collection_id": collection_id},
                ),
            )

            if module_name:
                module_node_id = f"module_{hashlib.md5((collection_id + module_name).encode()).hexdigest()[:8]}"
                self.kg.add_node(
                    module_node_id,
                    NodeData(
                        label=module_name,
                        node_type="Module",
                        metadata={"module_name": module_name},
                    ),
                )
                
                # Link Course -> Module -> Document
                self._add_edge(course_node_id, module_node_id, "HAS_MODULE")
                self._add_edge(module_node_id, doc_node_id, "CONTAINS_VIDEO")
            else:
                self._add_edge(course_node_id, doc_node_id, "CONTAINS_VIDEO")

        # 2. Iterate through chunks and build branches
        last_chunk_id_by_type = {}
        for i, chunk in enumerate(chunks):
            metadata = chunk.get("metadata", {})
            source_type = metadata.get("source_type", "text")
            
            # Create a Chunk Node
            chunk_node_id = f"chunk_{doc_id}_{i}"
            content = chunk.get("content", chunk.get("text", ""))
            self.kg.add_node(
                chunk_node_id,
                NodeData(
                    label=f"Chunk {i+1} ({source_type})",
                    node_type="Chunk",
                    metadata={
                        "page_number": metadata.get("page_number", 1),
                        "source_type": source_type,
                        "content": content[:200] + "...",
                    },
                ),
            )
            
            # Connect Chunk to Document directly
            self._add_edge(
                doc_node_id,
                chunk_node_id,
                "CONTAINS_CHUNK",
                metadata={"index": i, "source_type": source_type},
            )

            # Sequence links within the same modality
            prev_chunk_id = last_chunk_id_by_type.get(source_type)
            if prev_chunk_id:
                self._add_edge(prev_chunk_id, chunk_node_id, "NEXT")
            last_chunk_id_by_type[source_type] = chunk_node_id

        self.logger.info(f"Built document tree in graph for {source_file} with {len(chunks)} chunks.")
        return True

    def _add_edge(
        self,
        source_id: str,
        target_id: str,
        relation: str,
        *,
        metadata: Dict[str, Any] | None = None,
    ) -> None:
        """Add a graph edge through the interface contract."""
        edge_id = f"{source_id}:{relation}:{target_id}"
        _ = metadata
        self.kg.add_edge(
            edge_id,
            EdgeData(
                source=source_id,
                target=target_id,
                relation=relation,
                confidence=1.0,
                weight=1.0,
                source_file=None,
                source_location=None,
            ),
        )
