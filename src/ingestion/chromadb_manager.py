"""
ChromaDB Manager Module for ALP

Extracted from src/ingest.py for modular architecture.
Handles vector storage operations with ChromaDB.

This module provides:
- ChromaDB collection initialization
- Document storage with embeddings
- Duplicate detection
- Collection statistics

Dependencies:
- ChromaDB for vector storage
- src.utils for utilities
"""

import logging
import os
from typing import Any, Dict, List, Optional

# ChromaDB for vector storage
try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available. Vector storage will not work.")


class ChromaDBManager:
    """
    Manages the knowledge database where we store learned information.

    ChromaDB is like a smart library that stores:
    - Text chunks from your books
    - Vector embeddings (mathematical representations)
    - Metadata (which book, which page)

    Why ChromaDB? It's designed for AI applications:
    - Fast similarity search (find relevant information quickly)
    - Persistent storage (data saved to disk)
    - Efficient for large amounts of text

    Think of it as a librarian that:
    - Organizes all your book knowledge
    - Finds relevant information when you ask questions
    - Remembers where each piece of information came from

    Responsibilities:
    - Set up the database collection
    - Store text chunks with their embeddings
    - Detect duplicate files (don't process same book twice)
    - Track metadata (source file, page numbers)
    - Provide statistics (how many documents stored)
    - Support backup operations
    - Cache query results for faster repeated searches

    Example:
        >>> manager = ChromaDBManager(config, logger)
        >>> manager.initialize_collection()
        >>> manager.add_documents(chunks, embeddings, file_hash, metadata)
        >>> stats = manager.get_collection_stats()
        >>> print(f"Database contains {stats['document_count']} documents")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize ChromaDB manager with CLARA dual collection support.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self.client = None
        self.collection = None
        self.deep_collection = None  # CLARA deep collection
        self._query_cache = {}  # Cache for query results

        # Load from existing config structure
        chroma_config = config.get("chromadb", {})
        self.collection_name = chroma_config.get(
            "collection_name", "alp_knowledge_base"
        )
        self.persist_directory = chroma_config.get(
            "persist_directory", "data/chroma_db"
        )
        self.distance_metric = chroma_config.get("distance_metric", "cosine")
        self.query_cache_ttl = config.get("performance", {}).get("query_cache_ttl", 300)

        # Load CLARA configuration for deep collection
        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)
        self.deep_collection_name = clara_config.get(
            "deep_collection_name", "alp_deep_knowledge_base"
        )
        self.compression_threshold = clara_config.get("compression_threshold", 4096)

    def initialize_collection(self) -> None:
        """
        Initialize ChromaDB collection with CLARA dual collection support.

        Creates both standard and deep collections if they don't exist.
        Loads existing collections if they do.

        Implements fail-soft: logs errors but doesn't crash.
        """
        # If already initialized, skip
        if (
            self.collection is not None
            and self.client is not None
            and (not self.clara_enabled or self.deep_collection is not None)
        ):
            return

        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Install with: pip install chromadb"
            self.logger.error(error_msg)
            return

        try:
            # Ensure persist directory exists
            os.makedirs(self.persist_directory, exist_ok=True)

            # Initialize ChromaDB client with persistence
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )

            # Initialize standard collection
            self._initialize_single_collection(self.collection_name, "standard")

            # Initialize deep collection if CLARA is enabled
            if self.clara_enabled:
                self._initialize_single_collection(self.deep_collection_name, "deep")

            self.logger.info(
                f"ChromaDB collections initialized (standard: {self.collection_name}, deep: {self.deep_collection_name if self.clara_enabled else 'disabled'})"
            )

        except Exception as e:
            error_msg = f"Error initializing ChromaDB collections: {str(e)}"
            self.logger.error(error_msg)
            # Don't set to None if it was already initialized
            if self.collection is None:
                self.client = None
                self.collection = None
                self.deep_collection = None

    def _initialize_single_collection(
        self, collection_name: str, collection_type: str
    ) -> None:
        """
        Initialize a single ChromaDB collection.

        Args:
            collection_name: Name of the collection to initialize
            collection_type: Type ('standard' or 'deep') for logging
        """
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=collection_name)
            self.logger.info(
                f"Loaded existing {collection_type} ChromaDB collection: {collection_name}"
            )
        except Exception:
            # Collection doesn't exist, create it
            try:
                collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": self.distance_metric},
                )
                self.logger.info(
                    f"Created new {collection_type} ChromaDB collection: {collection_name}"
                )
            except Exception as create_error:
                # Collection might have been created between get and create
                try:
                    collection = self.client.get_collection(name=collection_name)
                    self.logger.info(
                        f"Loaded existing {collection_type} ChromaDB collection: {collection_name} (after create attempt)"
                    )
                except Exception:
                    raise create_error from None

        # Store in appropriate attribute
        if collection_type == "standard":
            self.collection = collection
        elif collection_type == "deep":
            self.deep_collection = collection

    def add_documents(
        self,
        chunks: List[Any],
        embeddings: List[List[float]],
        file_hash: str,
        metadata: Dict[str, Any],
    ) -> bool:
        """
        Add documents to collection with metadata.

        Implements fail-soft: returns False on error instead of crashing.

        Args:
            chunks: List of document chunks (LangChain Document objects)
            embeddings: List of embedding vectors
            file_hash: SHA256 hash of source file
            metadata: Additional metadata dictionary

        Returns:
            True if successful, False otherwise
        """
        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Cannot add documents."
            self.logger.error(error_msg)
            return False

        # Initialize collection if not already initialized
        if self.collection is None:
            try:
                self.initialize_collection()
            except Exception as e:
                error_msg = f"Cannot initialize collection: {str(e)}"
                self.logger.error(error_msg)
                return False

        if self.collection is None:
            error_msg = "ChromaDB collection not initialized"
            self.logger.error(error_msg)
            return False

        if not chunks or not embeddings:
            self.logger.warning("No chunks or embeddings provided")
            return False

        if len(chunks) != len(embeddings):
            error_msg = (
                f"Mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings"
            )
            self.logger.error(error_msg)
            return False

        try:
            # Extract texts from chunks
            texts = [
                chunk.page_content if hasattr(chunk, "page_content") else str(chunk)
                for chunk in chunks
            ]

            # Prepare metadata for each chunk
            metadatas = []
            ids = []

            for idx, chunk in enumerate(chunks):
                # Get chunk metadata (from LangChain Document or dict)
                chunk_metadata = {}
                if hasattr(chunk, "metadata"):
                    chunk_metadata = chunk.metadata.copy()
                elif isinstance(chunk, dict) and "metadata" in chunk:
                    chunk_metadata = chunk["metadata"].copy()

                # Merge with provided metadata
                combined_metadata = metadata.copy()
                combined_metadata.update(chunk_metadata)
                combined_metadata["file_hash"] = file_hash

                # Add processed timestamp
                from datetime import datetime

                combined_metadata["processed_at"] = datetime.now().isoformat()

                # Convert all metadata values to strings (ChromaDB requirement)
                string_metadata = {}
                for key, value in combined_metadata.items():
                    if value is None:
                        string_metadata[key] = ""
                    elif isinstance(value, (str, int, float, bool)):
                        string_metadata[key] = str(value)
                    else:
                        string_metadata[key] = str(value)

                metadatas.append(string_metadata)

                # Generate unique ID for each chunk
                chunk_id = f"{file_hash}_chunk_{idx}"
                ids.append(chunk_id)

            # Add to collection
            self.collection.add(
                embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids
            )

            self.logger.info(
                f"Added {len(chunks)} documents to ChromaDB collection "
                f"(file_hash: {file_hash[:16]}...)"
            )
            return True

        except Exception as e:
            error_msg = f"Error adding documents to ChromaDB: {str(e)}"
            self.logger.error(error_msg)
            return False

    def check_duplicate(self, file_hash: str) -> bool:
        """
        Check if file already processed using SHA256 hash.

        Implements fail-soft: returns False on error (assumes not duplicate).

        Args:
            file_hash: SHA256 hash of file

        Returns:
            True if duplicate found, False otherwise
        """
        if not CHROMADB_AVAILABLE:
            # If ChromaDB not available, assume not duplicate
            return False

        # Initialize collection if not already initialized
        if self.collection is None:
            try:
                self.initialize_collection()
            except Exception:
                return False

        if self.collection is None:
            return False

        try:
            # Query collection for documents with matching file_hash
            results = self.collection.get(
                where={"file_hash": file_hash},
                limit=1,
            )

            # If any results found, it's a duplicate
            if results and len(results.get("ids", [])) > 0:
                self.logger.info(
                    f"Duplicate file detected (file_hash: {file_hash[:16]}...)"
                )
                return True

            return False

        except Exception:
            # On error, assume not duplicate (fail-soft)
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get collection statistics.

        Implements fail-soft: returns minimal stats on error.

        Returns:
            Dictionary with statistics
        """
        stats = {
            "document_count": 0,
            "collection_name": self.collection_name,
            "distance_metric": self.distance_metric,
            "is_initialized": False,
            "persist_directory": self.persist_directory,
        }

        if not CHROMADB_AVAILABLE:
            stats["error"] = "ChromaDB not available"
            return stats

        if self.collection is None:
            stats["error"] = "Collection not initialized"
            return stats

        try:
            # Get count of documents
            try:
                all_data = self.collection.get(limit=None)
                document_count = len(all_data.get("ids", []))
            except Exception:
                peek_data = self.collection.peek(limit=1)
                document_count = len(peek_data.get("ids", [])) if peek_data else 0

            stats["document_count"] = document_count
            stats["is_initialized"] = True

            self.logger.debug(
                f"Collection stats: {document_count} documents in {self.collection_name}"
            )

        except Exception as e:
            error_msg = f"Error getting collection stats: {str(e)}"
            self.logger.warning(error_msg)
            stats["error"] = error_msg

        return stats


def create_chromadb_manager(
    config: Dict[str, Any], logger: logging.Logger
) -> ChromaDBManager:
    """
    Factory function to create ChromaDBManager instance.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        ChromaDBManager instance
    """
    return ChromaDBManager(config, logger)
