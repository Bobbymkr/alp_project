import logging
from unittest.mock import patch

from src.interfaces.factories import create_knowledge_graph_provider
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider
from src.learning.graph_factory import (
    connect_legacy_knowledge_graph_provider,
    create_legacy_knowledge_graph_provider,
    resolve_legacy_knowledge_graph_class,
)
from src.learning.knowledge_graph import KnowledgeGraphProvider


class StubLegacyProvider(KnowledgeGraphProvider):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__()
        self.connected = False

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False

    def is_connected(self) -> bool:
        return self.connected

    def clear(self) -> None:
        return None

    def add_node(self, node) -> bool:
        return True

    def get_node(self, node_id: str):
        return None

    def delete_node(self, node_id: str) -> bool:
        return True

    def add_edge(self, edge) -> bool:
        return True

    def get_edges(self, source_id=None, target_id=None, relationship=None):
        return []

    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        return True

    def get_neighbors(self, node_id: str, depth: int = 1):
        return {}

    def find_path(self, start_node_id: str, end_node_id: str, max_depth: int = 3):
        return []

    def get_graph_stats(self):
        return {"node_count": 0, "edge_count": 0}

    def export_graph(self):
        return {"nodes": [], "edges": []}


def test_learning_graph_factory_selects_networkx_by_default() -> None:
    with patch(
        "src.learning.graph_factory.resolve_legacy_knowledge_graph_class",
        return_value=StubLegacyProvider,
    ) as mock_resolve:
        provider = create_legacy_knowledge_graph_provider(
            {},
            logging.getLogger(__name__),
        )
        assert isinstance(provider, StubLegacyProvider)
        mock_resolve.assert_called_once_with("networkx")


def test_learning_graph_factory_selects_neo4j_when_configured() -> None:
    config = {"knowledge_graph": {"provider": "neo4j"}}
    with patch(
        "src.learning.graph_factory.resolve_legacy_knowledge_graph_class",
        return_value=StubLegacyProvider,
    ) as mock_resolve:
        provider = create_legacy_knowledge_graph_provider(
            config,
            logging.getLogger(__name__),
        )
        assert isinstance(provider, StubLegacyProvider)
        mock_resolve.assert_called_once_with("neo4j")


def test_learning_graph_factory_connects_legacy_provider() -> None:
    provider = StubLegacyProvider()
    connected = connect_legacy_knowledge_graph_provider(provider)
    assert connected is provider
    assert provider.is_connected() is True


def test_interface_graph_factory_delegates_to_learning_factory() -> None:
    stub_provider = StubLegacyProvider()
    with patch(
        "src.interfaces.factories.create_legacy_knowledge_graph_provider",
        return_value=stub_provider,
    ) as mock_create:
        provider = create_knowledge_graph_provider(
            {"knowledge_graph": {"provider": "networkx"}},
            logging.getLogger(__name__),
            connect=True,
        )

    assert isinstance(provider, ABCKnowledgeGraphProvider)
    assert stub_provider.is_connected() is True
    mock_create.assert_called_once()
