"""
ALP Chat Module - Retriever
Upgraded to Three-Tier Architecture for ALP Master Plan.

Author: Priya (Retrieval & Reasoning)
Phase: 4 — Retrieval + Synthesis
"""

import logging
from typing import Any, Dict, List, Optional

from src.retriever.graph_retriever import GraphRetriever
from src.retriever.vector_store import VectorStore
from src.learning.knowledge_graph import KnowledgeGraphProvider
try:
    from src.learning.graph_neo4j import GraphNeo4j
    from src.learning.graph_networkx import GraphNetworkX
except ImportError:
    pass

class SimpleVectorStoreWrapper(VectorStore):
    """Wraps ChromaDB to match VectorStore interface expectations."""
    def __init__(self, collection):
        self.collection = collection
        
    def similarity_search(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        results = self.collection.query(
            query_texts=[query],
            n_results=k,
            include=["documents", "metadatas", "distances"]
        )
        out = []
        if results and results.get("documents"):
            for i, doc in enumerate(results["documents"][0]):
                out.append({
                    "page_content": doc,
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                    "score": 1.0 - (results["distances"][0][i] if results.get("distances") else 0.0)
                })
        return out
        
    def add_texts(self, texts: List[str], metadatas: Optional[List[Dict[str, Any]]] = None, ids: Optional[List[str]] = None) -> List[str]:
        raise NotImplementedError("Wrapper is read-only for retrieval")
        
    def connect(self) -> bool:
        return True
        
    def delete_by_metadata(self, filter_dict: Dict[str, Any]) -> bool:
        raise NotImplementedError("Wrapper is read-only for retrieval")
        
    def get_collection_stats(self) -> Dict[str, Any]:
        return {"documents": self.collection.count()}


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
        try:
            from src.clara_fallback import CLARAFallbackManager

            if self.clara_enabled:
                self.fallback_manager = CLARAFallbackManager(config, logger)
        except ImportError:
            pass

    def set_collection(self, collection: Any) -> None:
        """Set ChromaDB collection and initialize the intelligent graph retriever."""
        self.collection = collection
        self.init_graph_retriever()
        
    def set_chroma_client(self, client: Any) -> None:
        self.chroma_client = client

    def _init_kg_provider(self) -> KnowledgeGraphProvider:
        """Initialize the configured Knowledge Graph provider."""
        kg_config = self.config.get("knowledge_graph", {})
        provider_type = kg_config.get("provider", "networkx")
        
        try:
            if provider_type == "neo4j":
                return GraphNeo4j(self.config, self.logger)
            else:
                return GraphNetworkX(self.config, self.logger)
        except Exception as e:
            self.logger.error(f"Failed to initialize KG provider: {e}")
            # Fallback to pure mock/empty provider gracefully
            return GraphNetworkX(self.config, self.logger)

    def init_graph_retriever(self):
        """Build the three-tier retriever once the collection is available."""
        if not self.collection:
            return
            
        vector_store = SimpleVectorStoreWrapper(self.collection)
        self.graph_retriever = GraphRetriever(
            self.config, 
            self.kg_provider, 
            vector_store, 
            self.logger
        )

    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """Main retrieval entrypoint. Delegates to the hybrid GraphRetriever."""
        if not self.graph_retriever:
            self.logger.warning("GraphRetriever not initialized. Calling set_collection() first.")
            return []
            
        try:
            results = self.graph_retriever.retrieve(question, top_k=self.retrieval_top_k)
            # Map back to old ChatEngine expectations (content, metadata, similarity)
            mapped = []
            for r in results:
                mapped.append({
                    "content": r.get("content", ""),
                    "metadata": r.get("metadata", {}),
                    "similarity": r.get("score", 0.8), # Semantic score placeholder
                    "source": r.get("source", "unknown")
                })
            return mapped
            
        except Exception as e:
            self.logger.error(f"Retrieval orchestrator failed: {e}")
            return []

    # ──────────────────────────────────────────────
    # Legacy Polyfills for ChatEngine Compatibility
    # ──────────────────────────────────────────────
    
    def retrieve_deep(self, question: str, use_deep: bool = False) -> List[Dict[str, Any]]:
        """Polyfill for old CLARA mode. Now just calls standard retrieve."""
        self.logger.debug("retrieve_deep called; routing to hybrid graph retrieve.")
        return self.retrieve_context(question)
        
    def retrieve_hierarchical(self, question: str) -> List[Dict[str, Any]]:
        """Polyfill for old hierarchical mode."""
        self.logger.debug("retrieve_hierarchical called; routing to hybrid graph retrieve.")
        return self.retrieve_context(question)
        
    def retrieve_with_perspectives(
        self, question: str, domain: Optional[str] = None, perspective_filter: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Polyfill. We rely on synthesis engine long-term."""
        self.logger.debug("retrieve_with_perspectives called; routing to hybrid.")
        return self.retrieve_context(question)

    def initialize_deep_collection(self) -> None:
        """Polyfill for ChatEngine initialization."""
        self.logger.debug("initialize_deep_collection called; ignoring in new architecture.")
        pass

        Returns:
            List of chunks with perspective metadata
        """
        if self.collection is None:
            self.logger.error("ChromaDB collection not initialized")
            return []

        try:
            where_filter: Optional[Dict[str, Any]] = None
            if domain or perspective_filter:
                conditions = []
                if domain:
                    conditions.append({"domain_tags": {"$contains": domain}})
                if perspective_filter:
                    if len(perspective_filter) == 1:
                        conditions.append({"perspective_type": perspective_filter[0]})
                    else:
                        conditions.append(
                            {"perspective_type": {"$in": perspective_filter}}
                        )
                if len(conditions) == 1:
                    where_filter = conditions[0]
                elif conditions:
                    where_filter = {"$and": conditions}

            results = self.collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k * 2,
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )

            chunks = []
            if results and results["documents"] and len(results["documents"]) > 0:
                documents = results["documents"][0]
                metadatas = results["metadatas"][0] if results["metadatas"] else []
                distances = results["distances"][0] if results["distances"] else []

                for idx, doc in enumerate(documents):
                    metadata = metadatas[idx] if idx < len(metadatas) else {}
                    distance = distances[idx] if idx < len(distances) else 1.0
                    similarity = 1.0 - distance

                    chunk = {
                        "content": doc,
                        "metadata": metadata,
                        "similarity": similarity,
                        "chunk_id": metadata.get("chunk_id", f"chunk_{idx}"),
                    }

                    chunk["perspective_type"] = metadata.get(
                        "perspective_type", "unclassified"
                    )
                    chunks.append(chunk)

            self.logger.info(
                f"Retrieved {len(chunks)} chunks with perspective filtering"
            )
            return chunks

        except Exception as e:
            self.logger.error(f"Error in retrieve_with_perspectives: {e}")
            return self.retrieve_context(question)
