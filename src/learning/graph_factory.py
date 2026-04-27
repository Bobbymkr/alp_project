"""Centralized construction helpers for learning knowledge-graph backends."""

from __future__ import annotations

import logging
from typing import Any

from src.learning.graph_contracts import KnowledgeGraphProvider


def resolve_legacy_knowledge_graph_class(provider_type: str) -> type[KnowledgeGraphProvider]:
    """Resolve the configured backend class lazily to avoid import cycles."""
    if provider_type == "neo4j":
        from src.learning.graph_neo4j import GraphNeo4j

        return GraphNeo4j

    from src.learning.graph_networkx import GraphNetworkX

    return GraphNetworkX


def create_legacy_knowledge_graph_provider(
    config: dict[str, Any],
    logger: logging.Logger,
) -> KnowledgeGraphProvider:
    """Create the configured legacy knowledge-graph backend."""
    kg_config = config.get("knowledge_graph", {})
    provider_type = str(kg_config.get("provider", "networkx")).lower()
    provider_cls = resolve_legacy_knowledge_graph_class(provider_type)
    return provider_cls(config, logger)


def connect_legacy_knowledge_graph_provider(
    provider: KnowledgeGraphProvider,
) -> KnowledgeGraphProvider:
    """Ensure a legacy provider is connected before use."""
    if not provider.is_connected():
        provider.connect()
    return provider
