"""
Factory helpers for Phase 1 interface-driven dependency construction.
"""

from __future__ import annotations

import logging
from typing import Any

from src.interfaces.adapters import (
    ChromaCollectionVectorStoreAdapter,
    ChromaDBManagerVectorStoreAdapter,
    CLARAFallbackManagerAdapter,
    LegacyKnowledgeGraphAdapter,
    OllamaLLMClientAdapter,
)
from src.interfaces.fallback import ABCFallbackManager
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider
from src.interfaces.llm_client import ABCLLMClient
from src.interfaces.vector_store import ABCVectorStore
from src.learning.graph_factory import (
    connect_legacy_knowledge_graph_provider,
    create_legacy_knowledge_graph_provider,
)
from src.learning.graph_contracts import KnowledgeGraphProvider


def ensure_knowledge_graph_provider(
    provider: KnowledgeGraphProvider | ABCKnowledgeGraphProvider,
) -> ABCKnowledgeGraphProvider:
    """Wrap a legacy graph provider when needed."""
    if isinstance(provider, ABCKnowledgeGraphProvider):
        return provider
    return LegacyKnowledgeGraphAdapter(provider)


def create_knowledge_graph_provider(
    config: dict[str, Any],
    logger: logging.Logger,
    *,
    connect: bool = False,
) -> ABCKnowledgeGraphProvider:
    """Create the configured graph backend and optionally connect it."""
    legacy_provider = create_legacy_knowledge_graph_provider(config, logger)
    if connect:
        legacy_provider = connect_legacy_knowledge_graph_provider(legacy_provider)
    provider = ensure_knowledge_graph_provider(legacy_provider)
    return provider


def create_llm_client(config: dict[str, Any]) -> ABCLLMClient:
    """Create an interface-backed Ollama client from config."""
    from src.chat.ollama_client import OllamaClient

    return OllamaLLMClientAdapter(OllamaClient.from_config(config))


def create_fallback_manager(
    config: dict[str, Any],
    logger: logging.Logger,
) -> ABCFallbackManager:
    """Create an interface-backed CLARA fallback manager from config."""
    from src.clara_fallback import create_fallback_manager as create_legacy_fallback

    return CLARAFallbackManagerAdapter(create_legacy_fallback(config, logger))


def create_vector_store_from_collection(
    collection: Any,
    *,
    client: Any = None,
    collection_name: str | None = None,
) -> ABCVectorStore:
    """Wrap a Chroma collection with the vector store interface."""
    return ChromaCollectionVectorStoreAdapter(
        collection,
        client=client,
        collection_name=collection_name,
    )


def create_vector_store_from_config(
    config: dict[str, Any],
    logger: logging.Logger,
) -> ABCVectorStore:
    """Create an interface-backed Chroma vector store from config."""
    from src.ingestion.chromadb_manager import create_chromadb_manager

    return ChromaDBManagerVectorStoreAdapter(
        create_chromadb_manager(config, logger)
    )
