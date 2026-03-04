"""
ALP Chat Module - Retriever
Vector database retrieval for RAG pipeline.
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional

try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

try:
    from src.retriever.hierarchical_retriever import (
        HierarchicalPageRetriever,
        create_hierarchical_retriever,
    )

    HIERARCHICAL_AVAILABLE = True
except ImportError:
    HIERARCHICAL_AVAILABLE = False

try:
    from src.perspective import PerspectiveType

    PERSPECTIVE_AVAILABLE = True
except ImportError:
    PERSPECTIVE_AVAILABLE = False


class Retriever:
    """
    Vector database retriever for RAG pipeline.

    Handles multiple retrieval strategies:
    - Standard retrieval from ChromaDB
    - Hierarchical retrieval (PageIndex)
    - Deep retrieval (CLARA mode)
    - Perspective-aware retrieval
    """

    def __init__(
        self,
        config: Dict[str, Any],
        logger: logging.Logger,
        chroma_client: Optional[Any] = None,
        collection: Optional[Any] = None,
    ):
        """
        Initialize retriever with configuration.

        Args:
            config: Configuration dictionary
            logger: Logger instance
            chroma_client: Optional pre-initialized ChromaDB client
            collection: Optional pre-initialized collection
        """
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
        """Set the collection reference."""
        self.collection = collection

    def set_chroma_client(self, client: Any) -> None:
        """Set the ChromaDB client reference."""
        self.chroma_client = client

    def initialize_hierarchical_retriever(self) -> bool:
        """Initialize hierarchical retriever if enabled."""
        if not self.pageindex_enabled or not HIERARCHICAL_AVAILABLE:
            return False

        if self.collection is None:
            return False

        try:
            self.hierarchical_retriever = create_hierarchical_retriever(
                vectorstore=self.collection,
                config=self.config,
                logger=self.logger,
            )
            self.logger.info("Hierarchical retriever initialized")
            return True
        except Exception as e:
            self.logger.warning(f"Failed to initialize hierarchical retriever: {e}")
            return False

    def initialize_deep_collection(self) -> bool:
        """Initialize connection to deep collection (CLARA)."""
        if not CHROMADB_AVAILABLE or self.chroma_client is None:
            return False

        try:
            self.deep_collection = self.chroma_client.get_collection(
                name=self.deep_collection_name
            )
            doc_count = self.deep_collection.count()
            self.logger.info(f"Deep collection connected: {doc_count} memory tokens")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize deep collection: {e}")
            return False

    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """
        Search the knowledge database for information related to the question.

        Args:
            question: The user's question

        Returns:
            List of relevant text chunks with content, metadata, and similarity
        """
        if self.collection is None:
            self.logger.error("ChromaDB collection not initialized")
            return []

        try:
            results = self.collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k,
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

                    chunks.append(
                        {"content": doc, "metadata": metadata, "similarity": similarity}
                    )

            self.logger.info(f"Retrieved {len(chunks)} chunks for question")
            return chunks

        except Exception as e:
            self.logger.error(f"Error retrieving context: {e}")
            return []

    def retrieve_hierarchical(self, question: str) -> List[Dict[str, Any]]:
        """
        Retrieve context using hierarchical PageIndex retrieval.

        Args:
            question: The user's question

        Returns:
            List of relevant chunks with metadata
        """
        if self.hierarchical_retriever is None:
            self.logger.warning(
                "Hierarchical retriever not initialized, using standard retrieval"
            )
            return self.retrieve_context(question)

        try:
            documents = self.hierarchical_retriever.invoke(question)

            chunks = []
            for doc in documents:
                metadata = doc.metadata if hasattr(doc, "metadata") else {}
                similarity = metadata.get("similarity", 0.5)

                chunks.append(
                    {
                        "content": doc.page_content
                        if hasattr(doc, "page_content")
                        else str(doc),
                        "metadata": metadata,
                        "similarity": similarity,
                    }
                )

            self.logger.info(
                f"Hierarchical retrieval: {len(chunks)} chunks from {len(documents)} parent docs"
            )

            if not chunks and self.hierarchical_retriever.fallback_enabled:
                return self.retrieve_context(question)

            return chunks

        except Exception as e:
            self.logger.error(f"Error in hierarchical retrieval: {e}")
            return self.retrieve_context(question)

    def retrieve_deep(
        self, question: str, use_deep: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Smart retriever that can search both standard and deep collections.

        Args:
            question: User's question
            use_deep: Force deep mode, otherwise auto-detect

        Returns:
            List of relevant chunks from appropriate collection
        """
        start_time = time.time()

        try:
            if not use_deep and self.clara_enabled:
                use_deep = self._should_use_deep_mode(question)

            if self.fallback_manager:
                context_size = len(question) * 4
                query_complexity = "complex" if use_deep else "simple"
                use_deep = self.fallback_manager.should_use_clara(
                    context_size, query_complexity
                )

            if use_deep and self.clara_enabled:
                result = self._retrieve_from_deep_collection(question)
            else:
                result = self.retrieve_context(question)

            if self.fallback_manager:
                retrieval_time = time.time() - start_time
                self.fallback_manager.monitor_performance(
                    "retrieval", retrieval_time, len(result) > 0
                )

            return result

        except Exception as e:
            self.logger.error(f"Error in retrieve_deep: {e}")
            return self.retrieve_context(question)

    def _should_use_deep_mode(self, question: str) -> bool:
        """
        Determine if deep mode should be used based on query analysis.

        Args:
            question: User question to analyze

        Returns:
            True if deep mode recommended
        """
        simple_indicators = [
            "what is",
            "name of",
            "who is",
            "where is",
            "when did",
            "how many",
            "list",
            "show",
            "find",
        ]

        complex_indicators = [
            "compare",
            "analyze",
            "relationship between",
            "impact of",
            "difference",
            "summary",
            "across",
            "multiple",
            "various",
            "comprehensive",
            "detailed",
            "explain",
            "relationship",
        ]

        question_lower = question.lower().strip()

        for indicator in complex_indicators:
            if indicator in question_lower:
                self.logger.info(f"Deep mode triggered by keyword: '{indicator}'")
                return True

        for indicator in simple_indicators:
            if indicator in question_lower:
                return False

        if len(question) > 100:
            return True

        return False

    def _retrieve_from_deep_collection(self, question: str) -> List[Dict[str, Any]]:
        """
        Retrieve from CLARA deep collection.

        Args:
            question: Query string

        Returns:
            List of relevant memory tokens with metadata
        """
        if self.deep_collection is None:
            if not self.initialize_deep_collection():
                return self.retrieve_context(question)

        try:
            results = self.deep_collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k,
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

                    enhanced_metadata = metadata.copy()
                    enhanced_metadata["collection_type"] = "deep"
                    enhanced_metadata["retrieval_mode"] = "clara"

                    chunks.append(
                        {
                            "content": doc,
                            "metadata": enhanced_metadata,
                            "similarity": similarity,
                        }
                    )

            self.logger.info(
                f"Retrieved {len(chunks)} memory tokens from deep collection"
            )
            return chunks

        except Exception as e:
            self.logger.error(f"Error retrieving from deep collection: {e}")
            return self.retrieve_context(question)

    def retrieve_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
        perspective_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve chunks with perspective metadata filtering.

        Args:
            question: User question
            domain: Optional domain filter
            perspective_filter: Optional list of perspective types to include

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
