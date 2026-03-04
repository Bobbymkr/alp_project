"""
Hierarchical Page Retriever Module for ALP
Version: 1.0
Description: Implements two-step hierarchical retrieval (Parent -> Children) to reduce noise
and improve precision in multi-source retrieval.

Architecture:
Step 1 (Coarse): Search Parent documents (Pages/Segments) to find top-K relevant containers
Step 2 (Fine): Search Child documents (Chunks) only within those K containers

This follows the "Sovereign AI" principle - all processing is local/offline.
"""

import logging
from typing import Any, Dict, List, Optional

from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document


class HierarchicalPageRetriever(BaseRetriever):
    """
    Hierarchical retriever that implements two-step retrieval for better precision.

    Instead of searching all chunks (flat retrieval), this retriever:
    1. First finds the most relevant parent documents (pages/segments/files)
    2. Then searches only within those parents for specific chunks

    This reduces noise by focusing on high-signal areas of documents.

    Attributes:
        vectorstore: ChromaDB vector store instance
        top_k_parents: Number of parent containers to search (default: 5)
        top_k_children: Total number of child chunks to return (default: 10)
        logger: Logger instance for tracking operations
        fallback_enabled: Whether to fall back to flat search if no parents found

    Example:
        >>> retriever = HierarchicalPageRetriever(
        ...     vectorstore=chromadb,
        ...     top_k_parents=5,
        ...     top_k_children=10
        ... )
        >>> docs = retriever.invoke("What is machine learning?")
    """

    def __init__(
        self,
        vectorstore: Any,
        top_k_parents: int = 5,
        top_k_children: int = 10,
        logger: Optional[logging.Logger] = None,
        fallback_enabled: bool = True,
    ):
        """
        Initialize the hierarchical retriever.

        Args:
            vectorstore: ChromaDB or compatible vector store
            top_k_parents: Number of parent documents to retrieve (Step 1)
            top_k_children: Total number of child chunks to return (Step 2)
            logger: Logger instance (creates default if None)
            fallback_enabled: If True, falls back to flat search when no parents found
        """
        self.vectorstore = vectorstore
        self.top_k_parents = top_k_parents
        self.top_k_children = top_k_children
        self.fallback_enabled = fallback_enabled
        self.logger = logger or logging.getLogger(__name__)

        self.logger.info(
            f"HierarchicalPageRetriever initialized: "
            f"top_k_parents={top_k_parents}, top_k_children={top_k_children}"
        )

    def _get_relevant_documents(self, query: str, *, run_manager: Any = None) -> List[Document]:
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
        try:
            # STEP 1: COARSE GRAIN SEARCH - Find the most relevant parent containers
            self.logger.debug(f"Step 1: Searching for top {self.top_k_parents} parents")

            parent_results = self._search_parents(query)

            if not parent_results:
                self.logger.warning("No parent documents found")
                if self.fallback_enabled:
                    self.logger.info(
                        "Falling back to flat retrieval (legacy data detected)"
                    )
                    return self._fallback_flat_search(query)
                return []

            # Extract parent IDs for Step 2
            parent_ids = [doc.metadata.get("parent_id") for doc in parent_results]
            parent_ids_str: List[str] = [str(pid) for pid in parent_ids if pid]  # Filter out None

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
            self.logger.error(f"Error in hierarchical retrieval: {e}")
            if self.fallback_enabled:
                self.logger.info("Falling back to flat retrieval due to error")
                return self._fallback_flat_search(query)
            return []

    def _search_parents(self, query: str) -> List[Document]:
        """
        Step 1: Search for parent documents (pages/segments/files).

        Parents are high-level containers that represent:
        - PDF pages
        - Video segments (5-minute blocks)
        - Code files

        Args:
            query: Search query

        Returns:
            List of parent Document objects with metadata containing parent_id
        """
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
            self.logger.error(f"Error searching parents: {e}")
            return []

    def _search_children(self, query: str, parent_ids: List[str]) -> List[Document]:
        """
        Step 2: Search for child chunks within specific parent containers.

        Distributes the top_k_children budget across all selected parents.
        For example: 10 children across 5 parents = 2 chunks per parent.

        Args:
            query: Search query
            parent_ids: List of parent IDs to search within

        Returns:
            List of child Document objects from the specified parents
        """
        if not parent_ids:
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

        # If we got fewer results than requested, try to get more from top parents
        if len(child_results) < self.top_k_children and parent_ids:
            remaining = self.top_k_children - len(child_results)
            self.logger.debug(f"Getting {remaining} additional chunks from top parent")

            try:
                additional = self.vectorstore.similarity_search(
                    query,
                    filter={"type": "child", "parent_id": parent_ids[0]},
                    k=remaining,
                )
                # Add only documents we don't already have
                existing_content = {doc.page_content for doc in child_results}
                for doc in additional:
                    if doc.page_content not in existing_content:
                        child_results.append(doc)
                        if len(child_results) >= self.top_k_children:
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
            results: List[Document] = self.vectorstore.similarity_search(query, k=self.top_k_children)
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
) -> HierarchicalPageRetriever:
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
