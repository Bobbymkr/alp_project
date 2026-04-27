"""Lazy public exports for the ALP interfaces package."""

from __future__ import annotations

from importlib import import_module
from typing import Any

_EXPORT_MAP = {
    "ABCFallbackManager": ("src.interfaces.fallback", "ABCFallbackManager"),
    "FallbackConfig": ("src.interfaces.fallback", "FallbackConfig"),
    "FallbackResult": ("src.interfaces.fallback", "FallbackResult"),
    "create_knowledge_graph_provider": (
        "src.interfaces.factories",
        "create_knowledge_graph_provider",
    ),
    "create_fallback_manager": ("src.interfaces.factories", "create_fallback_manager"),
    "create_llm_client": ("src.interfaces.factories", "create_llm_client"),
    "create_vector_store_from_config": (
        "src.interfaces.factories",
        "create_vector_store_from_config",
    ),
    "create_vector_store_from_collection": (
        "src.interfaces.factories",
        "create_vector_store_from_collection",
    ),
    "ensure_knowledge_graph_provider": (
        "src.interfaces.factories",
        "ensure_knowledge_graph_provider",
    ),
    "ABCKnowledgeGraphProvider": (
        "src.interfaces.knowledge_graph",
        "ABCKnowledgeGraphProvider",
    ),
    "EdgeData": ("src.interfaces.knowledge_graph", "EdgeData"),
    "KnowledgeGraphStats": ("src.interfaces.knowledge_graph", "KnowledgeGraphStats"),
    "NodeData": ("src.interfaces.knowledge_graph", "NodeData"),
    "ABCLLMClient": ("src.interfaces.llm_client", "ABCLLMClient"),
    "LLMConfig": ("src.interfaces.llm_client", "LLMConfig"),
    "LLMResponse": ("src.interfaces.llm_client", "LLMResponse"),
    "ABCRetriever": ("src.interfaces.retriever", "ABCRetriever"),
    "RetrievalQuery": ("src.interfaces.retriever", "RetrievalQuery"),
    "RetrievalResult": ("src.interfaces.retriever", "RetrievalResult"),
    "ABCVectorStore": ("src.interfaces.vector_store", "ABCVectorStore"),
    "SearchResult": ("src.interfaces.vector_store", "SearchResult"),
    "VectorConfig": ("src.interfaces.vector_store", "VectorConfig"),
}

__all__ = list(_EXPORT_MAP)


def __getattr__(name: str) -> Any:
    """Load interface exports on demand."""
    if name not in _EXPORT_MAP:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module_name, attribute_name = _EXPORT_MAP[name]
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """Expose lazy exports to interactive tooling."""
    return sorted(list(globals().keys()) + __all__)
