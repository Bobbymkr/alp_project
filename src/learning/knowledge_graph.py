"""Compatibility facade for the legacy learning knowledge-graph contract."""

from src.learning.graph_contracts import Edge, KnowledgeGraphProvider, Node

__all__ = ["Edge", "KnowledgeGraphProvider", "Node"]
