"""
Vector Store Interface for ALP.

Provides a unified interface for vector database operations,
abstracting underlying implementations (like ChromaDB).

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class VectorStore(ABC):
    """Abstract interface for vector database operations."""

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to the vector store."""
        pass

    @abstractmethod
    def add_texts(
        self, 
        texts: List[str], 
        metadata: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add raw texts to the vector store."""
        pass

    @abstractmethod
    def similarity_search(
        self, 
        query: str, 
        k: int = 5, 
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        pass
        
    @abstractmethod
    def delete_by_metadata(self, filter_dict: Dict[str, Any]) -> bool:
        """Delete documents matching the metadata filter."""
        pass
        
    @abstractmethod
    def get_collection_stats(self) -> Dict[str, Any]:
        """Return statistics about the vector store."""
        pass
