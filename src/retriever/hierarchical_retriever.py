"""
Hierarchical Tree Retriever for ALP.

Navigates the Document Tree (Document -> Chunk) stored in the Knowledge Graph.
Uses the LLM to evaluate chunk summaries and determine relevance BEFORE 
pulling full text vectors, optimizing context window usage and precision.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 4 — Retrieval + Synthesis
"""

import logging
from typing import Any, Dict, List, Optional

from src.chat.generator import create_generator
from src.learning.knowledge_graph import KnowledgeGraphProvider


class TreeReasoningRetriever:
    """
    LLM-powered retriever that navigates the structural Document Tree.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        kg_provider: KnowledgeGraphProvider,
        logger: logging.Logger
    ):
        self.config = config
        self.kg = kg_provider
        self.logger = logger
        
        # We need an LLM to reason about tree nodes
        self.generator = create_generator(config, logger)
        if not self.generator.initialize():
            self.logger.error("TreeRetriever failed to initialize generator.")

    def retrieve(self, query: str, top_k_docs: int = 3, top_k_chunks: int = 5) -> List[Dict[str, Any]]:
        """
        Two-step tree traversal with LLM reasoning.
        1. Find most relevant Document nodes based on query.
        2. Evaluate child Chunk nodes of those documents using LLM.
        """
        if not self.kg.is_connected():
            self.logger.warning("Graph not connected, TreeRetriever returning empty.")
            return []
            
        self.logger.info(f"TreeReasoning search for: '{query}'")
        
        try:
            # Step 1: Broad Document Selection (Mocked text search for now)
            # In Neo4j this would be FullText index or vector search on the Document nodes
            doc_nodes = self._find_candidate_documents(query, limit=top_k_docs)
            
            if not doc_nodes:
                self.logger.warning("No candidate documents found in tree.")
                return []
                
            selected_chunks = []
            
            # Step 2: Fine-grained Chunk Selection via LLM Evaluation
            for doc in doc_nodes:
                chunks = self._get_document_chunks(doc["id"])
                
                # Ask LLM which chunks are relevant based on summaries/snippets
                relevant_chunks = self._evaluate_chunks_with_llm(query, chunks, limit=top_k_chunks)
                selected_chunks.extend(relevant_chunks)
                
            # Limit total results
            # Sort by simulated relevance score
            selected_chunks.sort(key=lambda x: x.get("relevance_score", 0.0), reverse=True)
            return selected_chunks[:top_k_chunks]
            
        except Exception as e:
            self.logger.error(f"Error in TreeReasoning retrieval: {e}")
            return []

    def _find_candidate_documents(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Find the top N document nodes relevant to the query."""
        # Note: This requires full text search index on Neo4j.
        # For simplicity in this codebase, we pull all Document nodes 
        # and do a naive keyword match or rely on VectorStore fallback.
        try:
            # Hacky scan for demo purposes where Neo4j vector indexing isn't set up
            if hasattr(self.kg, "driver") and self.kg.driver:
                q = """
                MATCH (d:Entity:Document)
                RETURN d.id AS id, d.label AS label, d.filepath AS filepath
                LIMIT $limit
                """
                docs = []
                with self.kg.driver.session(database=self.kg.database) as session:
                    res = session.run(q, limit=limit)
                    for record in res:
                        docs.append(dict(record))
                return docs
            else:
                # NetworkX fallback
                docs = []
                for node_id in list(self.kg.graph.nodes):
                    node = self.kg.get_node(node_id)
                    if node and node.type == "Document":
                        docs.append({
                            "id": node.id, 
                            "label": node.label,
                            "filepath": node.properties.get("filepath", "")
                        })
                return docs[:limit]
        except Exception as e:
            self.logger.error(f"Failed to find candidate docs: {e}")
            return []

    def _get_document_chunks(self, doc_id: str) -> List[Dict[str, Any]]:
        """Given a document node, get its child chunks."""
        chunks = []
        try:
            edges = self.kg.get_edges(source_id=doc_id, relationship="CONTAINS_CHUNK")
            for edge in edges:
                chunk_node = self.kg.get_node(edge.target_id)
                if chunk_node:
                    chunks.append({
                        "id": chunk_node.id,
                        "label": chunk_node.label,
                        "content": chunk_node.properties.get("content", ""),
                        "page_number": chunk_node.properties.get("page_number", 1)
                    })
            return chunks
        except Exception as e:
            self.logger.error(f"Failed to get chunks for {doc_id}: {e}")
            return []

    def _evaluate_chunks_with_llm(self, query: str, chunks: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Use the generator to reason about which chunks answer the query."""
        if not chunks:
            return []
            
        sys_prompt = "You are an expert retrieval screener. Evaluate if the snippet answers the query."
        
        relevant = []
        # Batching or iterative depending on token limit. We'll do a simple iterative loop.
        for chunk in chunks:
            content = chunk.get("content", "")
            if len(content) < 10:
                continue
                
            prompt = f"Query: {query}\n\nSnippet: {content}\n\nIs this highly relevant? Reply ONLY 'YES' or 'NO'."
            
            try:
                if hasattr(self.generator, "generate_answer"):
                    ans = self.generator.generate_answer(prompt, sys_prompt).strip().upper()
                    if "YES" in ans:
                        # Add simulated relevance score based on basic mechanics
                        chunk["relevance_score"] = 0.85
                        relevant.append(chunk)
                        if len(relevant) >= limit:
                            break
            except Exception as e:
                self.logger.debug(f"LLM eval failed for chunk {chunk['id']}: {e}")
                
        return relevant
