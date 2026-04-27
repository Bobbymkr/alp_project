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

from langchain_core.documents import Document
from src.chat.generator import create_generator
from src.interfaces.factories import ensure_knowledge_graph_provider
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider


class TreeReasoningRetriever:
    """
    LLM-powered retriever that navigates the structural Document Tree.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        kg_provider: Any,
        logger: logging.Logger,
    ):
        self.config = config
        self.kg: ABCKnowledgeGraphProvider = ensure_knowledge_graph_provider(
            kg_provider
        )
        self.logger = logger
        self.vectorstore: Any = None

        # We need an LLM to reason about tree nodes
        self.generator = create_generator(config, logger)
        if not self.generator.initialize():
            self.logger.error("TreeRetriever failed to initialize generator.")

    def retrieve(
        self, query: str, top_k_docs: int = 3, top_k_chunks: int = 5
    ) -> List[Dict[str, Any]]:
        """Fail-soft structural retrieval over the shared vector store.

        The full parent/child hierarchy flow is still under construction.
        For now we use the shared vector index so structural queries remain
        operational instead of crashing.
        """
        if self.vectorstore is None:
            self.logger.warning(
                "TreeReasoningRetriever has no vector store bound; returning no results."
            )
            return []

        try:
            docs = self.vectorstore.similarity_search(query, k=top_k_chunks)
            return [
                {
                    "content": doc.get("page_content", ""),
                    "metadata": doc.get("metadata", {}),
                    "source": "tree",
                    "score": doc.get("score", 0.0),
                }
                for doc in docs
            ]
        except Exception as e:
            self.logger.error(f"Structural retrieval fallback failed: {e}")
            return []

    def _get_relevant_documents(
        self, query: str, *, run_manager: Any = None
    ) -> List[Document]:
        """
        Execute two-step hierarchical retrieval.

        Step 1: Find most relevant parent documents (coarse search)
        Step 2: Search for chunks only within those parents (fine search)

        Args:
            query: The search query string

        Returns:
            List of relevant Document objects (child chunks)

        Note:
            If no parents are found and fallback_enabled is True,
            falls back to standard flat retrieval for backwards compatibility.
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

            # Extract parent IDs for Step 2
            parent_ids = [doc.metadata.get("parent_id") for doc in parent_results]
            parent_ids_str: List[str] = [
                str(pid) for pid in parent_ids if pid
            ]  # Filter out None

            self.logger.debug(
                f"Found {len(parent_ids_str)} parent containers: {parent_ids_str}"
            )

            # STEP 2: FINE GRAIN SEARCH - Search for chunks within selected parents
            child_results = self._search_children(query, parent_ids_str)

            self.logger.info(
                f"Hierarchical retrieval complete: "
                f"{len(parent_results)} parents -> {len(child_results)} children"
            )

            return child_results

        except Exception as e:
            self.logger.error(f"Error in TreeReasoning retrieval: {e}")
            return []

    def _find_candidate_documents(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Find the top N document nodes relevant to the query."""
        # Note: This requires full text search index on Neo4j.
        # For simplicity in this codebase, we pull all Document nodes
        # and do a naive keyword match or rely on VectorStore fallback.
        try:
            # Use ChromaDB's similarity_search with metadata filter
            # Only search documents where type == 'parent'
            parent_results: List[Document] = self.vectorstore.similarity_search(
                query,
                filter={"type": "parent"},
                k=self.top_k_parents,
            )

            self.logger.debug(f"Parent search returned {len(parent_results)} results")
            return parent_results

        except Exception as e:
            self.logger.error(f"Failed to find candidate docs: {e}")
            return []

    def _get_document_chunks(self, doc_id: str) -> List[Dict[str, Any]]:
        """Given a document node, get its child chunks."""
        chunks = []
        try:
            for neighbor_id, edge in self.kg.get_neighbors(doc_id):
                if edge.relation != "CONTAINS_CHUNK":
                    continue
                chunk_node = self.kg.get_node(neighbor_id)
                if chunk_node:
                    metadata = chunk_node.metadata or {}
                    chunks.append(
                        {
                            "id": neighbor_id,
                            "label": chunk_node.label,
                            "content": metadata.get("content", ""),
                            "page_number": metadata.get("page_number", 1),
                        }
                    )
            return chunks
        except Exception as e:
            self.logger.error(f"Failed to get chunks for {doc_id}: {e}")
            return []

        child_results = []

        # Calculate how many chunks to get per parent
        # Ensure at least 1 chunk per parent, distribute remainder
        chunks_per_parent = max(1, self.top_k_children // len(parent_ids))

        self.logger.debug(
            f"Searching {len(parent_ids)} parents, "
            f"~{chunks_per_parent} chunks per parent"
        )

        for parent_id in parent_ids:
            try:
                # Search for chunks belonging to this specific parent
                # Use metadata filter: type=child AND parent_id=specific_id
                children: List[Document] = self.vectorstore.similarity_search(
                    query,
                    filter={"type": "child", "parent_id": parent_id},
                    k=chunks_per_parent,
                )

                child_results.extend(children)
                self.logger.debug(f"Parent {parent_id}: found {len(children)} children")

            except Exception as e:
                self.logger.warning(f"Error searching children for {parent_id}: {e}")
                continue

            prompt = f"Query: {query}\n\nSnippet: {content}\n\nIs this highly relevant? Reply ONLY 'YES' or 'NO'."

            try:
                if hasattr(self.generator, "generate_answer"):
                    ans = (
                        self.generator.generate_answer(prompt, sys_prompt)
                        .strip()
                        .upper()
                    )
                    if "YES" in ans:
                        # Add simulated relevance score based on basic mechanics
                        chunk["relevance_score"] = 0.85
                        relevant.append(chunk)
                        if len(relevant) >= limit:
                            break
            except Exception as e:
                self.logger.warning(f"Error getting additional children: {e}")

        return child_results[: self.top_k_children]

    def _fallback_flat_search(self, query: str) -> List[Document]:
        """
        Fallback to standard flat retrieval when hierarchical fails.

        This provides backwards compatibility for:
        - Legacy data without parent_id metadata
        - Error conditions in hierarchical search

        Args:
            query: Search query

        Returns:
            List of Document objects from flat search
        """
        try:
            self.logger.debug("Executing fallback flat search")
            results: List[Document] = self.vectorstore.similarity_search(
                query, k=self.top_k_children
            )
            self.logger.info(f"Flat fallback returned {len(results)} results")
            return results
        except Exception as e:
            self.logger.error(f"Fallback flat search also failed: {e}")
            return []

    def get_parent_stats(self) -> Dict[str, Any]:
        """
        Get statistics about parent documents in the vector store.

        Useful for debugging and monitoring the hierarchical index.

        Returns:
            Dictionary with statistics:
            - parent_count: Number of parent documents
            - child_count: Number of child documents
            - avg_children_per_parent: Average children per parent
        """
        try:
            # Get all documents
            all_docs = self.vectorstore.get()

            if not all_docs or not all_docs.get("metadatas"):
                return {
                    "parent_count": 0,
                    "child_count": 0,
                    "avg_children_per_parent": 0,
                }

            metadatas = all_docs["metadatas"]

            parent_count = sum(1 for m in metadatas if m.get("type") == "parent")
            child_count = sum(1 for m in metadatas if m.get("type") == "child")

            avg_children = child_count / parent_count if parent_count > 0 else 0

            return {
                "parent_count": parent_count,
                "child_count": child_count,
                "avg_children_per_parent": round(avg_children, 2),
            }

        except Exception as e:
            self.logger.error(f"Error getting parent stats: {e}")
            return {
                "parent_count": 0,
                "child_count": 0,
                "avg_children_per_parent": 0,
                "error": str(e),
            }


def create_hierarchical_retriever(
    vectorstore: Any,
    config: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None,
) -> Any:
    """
    Factory function to create a hierarchical retriever with configuration.

    Args:
        vectorstore: ChromaDB vector store instance
        config: Configuration dictionary (optional, uses defaults if not provided)
        logger: Logger instance (optional)

    Returns:
        Configured HierarchicalPageRetriever instance

    Example:
        >>> from src.utils import load_config
        >>> config = load_config()
        >>> retriever = create_hierarchical_retriever(chromadb, config)
    """
    if config is None:
        config = {}

    pageindex_config = config.get("pageindex", {})

    # Only enable if explicitly configured
    if not pageindex_config.get("enabled", False):
        logger = logger or logging.getLogger(__name__)
        logger.info("PageIndex disabled in config, using standard retriever")
        # Return a simple wrapper that behaves like the old retriever
        return HierarchicalPageRetriever(
            vectorstore=vectorstore,
            top_k_parents=5,
            top_k_children=pageindex_config.get("top_k_children", 10),
            logger=logger,
            fallback_enabled=True,
        )

    return HierarchicalPageRetriever(
        vectorstore=vectorstore,
        top_k_parents=pageindex_config.get("top_k_parents", 5),
        top_k_children=pageindex_config.get("top_k_children", 10),
        logger=logger,
        fallback_enabled=pageindex_config.get("fallback_to_flat", True),
    )
