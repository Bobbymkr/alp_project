"""
ALP Chat Module - Retriever
Upgraded to Three-Tier Architecture for ALP Master Plan.

Author: Priya (Retrieval & Reasoning)
Phase: 4 — Retrieval + Synthesis
"""

import logging
from typing import Any, Dict, List, Optional

from src.interfaces.factories import (
    create_fallback_manager,
    create_knowledge_graph_provider,
    create_vector_store_from_collection,
)
from src.retriever.graph_retriever import GraphRetriever


class Retriever:
    """
    Retrieval Orchestrator connecting ChatEngine to the backend GraphRetriever.
    Deprecates old CLARA/PageIndex toggles in favor of automatic query classification
    within the GraphRetriever.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        logger: logging.Logger,
        chroma_client: Optional[Any] = None,
        collection: Optional[Any] = None,
    ):
        self.config = config
        self.logger = logger
        self.chroma_client = chroma_client
        self.collection = collection

        rag_config = config.get("rag", {})
        self.retrieval_top_k = rag_config.get("retrieval_top_k", 5)
        self.similarity_threshold = rag_config.get("similarity_threshold", 0.7)

        chroma_config = config.get("chromadb", {})
        self.collection_name = chroma_config.get(
            "collection_name", "alp_knowledge_base"
        )
        self.persist_directory = chroma_config.get(
            "persist_directory", "data/chroma_db"
        )

        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)
        self.deep_collection_name = clara_config.get(
            "deep_collection_name", "alp_deep_knowledge_base"
        )
        self.deep_collection = None

        pageindex_config = config.get("pageindex", {})
        self.pageindex_enabled = pageindex_config.get("enabled", False)
        self.hierarchical_retriever: Any = None

        self.fallback_manager: Any = None
        self.kg_provider: Any = None
        self.graph_retriever: Any = None
        if self.clara_enabled:
            try:
                self.fallback_manager = create_fallback_manager(config, logger)
            except ImportError:
                pass

    def set_collection(self, collection: Any) -> None:
        """Set ChromaDB collection and initialize the intelligent graph retriever."""
        self.collection = collection
        self.init_graph_retriever()

    def set_chroma_client(self, client: Any) -> None:
        self.chroma_client = client

    def _init_kg_provider(self) -> Any:
        """Initialize the configured Knowledge Graph provider."""
        try:
            return create_knowledge_graph_provider(
                self.config,
                self.logger,
                connect=True,
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize KG provider: {e}")
            return create_knowledge_graph_provider(
                {
                    **self.config,
                    "knowledge_graph": {
                        **self.config.get("knowledge_graph", {}),
                        "provider": "networkx",
                    },
                },
                self.logger,
                connect=True,
            )

    def init_graph_retriever(self):
        """Build the three-tier retriever once the collection is available."""
        if not self.collection:
            return

        self.kg_provider = self._init_kg_provider()
        vector_store = create_vector_store_from_collection(
            self.collection,
            client=self.chroma_client,
            collection_name=self.collection_name,
        )
        self.graph_retriever = GraphRetriever(
            self.config, self.kg_provider, vector_store, self.logger
        )

    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """Main retrieval entrypoint. Delegates to the hybrid GraphRetriever."""
        if not self.graph_retriever:
            self.logger.warning(
                "GraphRetriever not initialized. Calling set_collection() first."
            )
            return []

        try:
            results = self.graph_retriever.retrieve(
                question, top_k=self.retrieval_top_k
            )
            # Map back to old ChatEngine expectations (content, metadata, similarity)
            mapped = []
            for r in results:
                mapped.append(
                    {
                        "content": r.get("content", ""),
                        "metadata": r.get("metadata", {}),
                        "similarity": r.get("score", 0.8),  # Semantic score placeholder
                        "source": r.get("source", "unknown"),
                    }
                )
            return mapped

        except Exception as e:
            self.logger.error(f"Retrieval orchestrator failed: {e}")
            return []

    # ──────────────────────────────────────────────
    # Legacy Polyfills for ChatEngine Compatibility
    # ──────────────────────────────────────────────

    def retrieve_deep(
        self, question: str, use_deep: bool = False
    ) -> List[Dict[str, Any]]:
        """Polyfill for old CLARA mode. Now just calls standard retrieve."""
        self.logger.debug("retrieve_deep called; routing to hybrid graph retrieve.")
        return self.retrieve_context(question)

    def retrieve_hierarchical(self, question: str) -> List[Dict[str, Any]]:
        """Polyfill for old hierarchical mode."""
        self.logger.debug(
            "retrieve_hierarchical called; routing to hybrid graph retrieve."
        )
        return self.retrieve_context(question)

    def retrieve_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
        perspective_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Polyfill. We rely on synthesis engine long-term."""
        self.logger.debug("retrieve_with_perspectives called; routing to hybrid.")
        return self.retrieve_context(question)

    def initialize_deep_collection(self) -> None:
        """Polyfill for ChatEngine initialization."""
        self.logger.debug(
            "initialize_deep_collection called; ignoring in new architecture."
        )
        pass

    def initialize_hierarchical_retriever(self) -> None:
        """Polyfill for ChatEngine initialization."""
        self.logger.debug(
            "initialize_hierarchical_retriever called; ignoring in new architecture."
        )
        pass
