import logging

from src.interfaces.knowledge_graph import (
    ABCKnowledgeGraphProvider,
    EdgeData,
    KnowledgeGraphStats,
    NodeData,
)
from src.learning.correction_handler import CorrectionHandler
from src.learning.domain_readiness import DomainReadiness
from src.learning.knowledge_exporter import KnowledgeExporter
from src.retriever.document_tree_builder import DocumentTreeBuilder


class RecordingInterfaceGraph(ABCKnowledgeGraphProvider):
    def __init__(self, connected: bool = True) -> None:
        self.connected = connected
        self.nodes: dict[str, NodeData] = {}
        self.edges: list[tuple[str, EdgeData]] = []

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False

    def is_connected(self) -> bool:
        return self.connected

    def add_node(self, node_id: str, data: NodeData) -> None:
        self.nodes[node_id] = data

    def add_edge(self, edge_id: str, data: EdgeData) -> None:
        self.edges.append((edge_id, data))

    def get_node(self, node_id: str) -> NodeData | None:
        return self.nodes.get(node_id)

    def get_neighbors(self, node_id: str):
        for _, edge in self.edges:
            if edge.source == node_id:
                yield edge.target, edge

    def iter_nodes(self):
        return iter(self.nodes.items())

    def search_nodes(self, query: str, limit: int = 10):
        return iter(())

    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        return None

    def get_stats(self) -> KnowledgeGraphStats:
        return KnowledgeGraphStats(
            node_count=8,
            edge_count=10,
            node_types={"concept": 8},
            relation_types={"RELATED": 10},
        )

    def save(self, path: str) -> None:
        return None

    def load(self, path: str) -> None:
        return None

    def clear(self) -> None:
        self.nodes.clear()
        self.edges.clear()


class StubSynthesis:
    def detect_patterns(self, domain_filter=None):
        return [{"type": "Community Cluster", "insight": "Strong concept hub", "confidence": 0.8}]

    def find_knowledge_gaps(self):
        return [{"type": "Gap", "recommendation": "Add more evidence"}]


class StubBalancer:
    def assess_balance(self, domain_filter=None):
        return {
            "status": "DIVERSE",
            "metrics": {"total_claims_analyzed": 2, "balance_ratio": 0.5},
            "flagged_claims": [],
        }


def test_domain_readiness_uses_interface_stats() -> None:
    readiness = DomainReadiness(RecordingInterfaceGraph(), logging.getLogger(__name__))

    report = readiness.assess()

    assert report["metrics"]["node_count"] == 8
    assert report["metrics"]["edge_count"] == 10
    assert report["status"] == "DEVELOPING"


def test_correction_handler_accepts_interface_graph() -> None:
    handler = CorrectionHandler(RecordingInterfaceGraph(), logging.getLogger(__name__))
    assert handler.mark_fact_incorrect("fact-1", "bad source") is True


def test_document_tree_builder_uses_interface_contract_and_generic_chunk_edge() -> None:
    graph = RecordingInterfaceGraph()
    builder = DocumentTreeBuilder(graph, logging.getLogger(__name__))

    ok = builder.build_tree(
        [
            {"content": "first chunk", "metadata": {"source_type": "text", "page_number": 1}},
            {"content": "second chunk", "metadata": {"source_type": "text", "page_number": 2}},
        ],
        "docs/sample.pdf",
    )

    assert ok is True
    assert any(edge.relation == "CONTAINS_CHUNK" for _, edge in graph.edges)
    assert all("CONTAINS_CHUNK_" not in edge.relation for _, edge in graph.edges)


def test_knowledge_exporter_uses_interface_friendly_collaborators() -> None:
    graph = RecordingInterfaceGraph()
    readiness = DomainReadiness(graph, logging.getLogger(__name__))
    exporter = KnowledgeExporter(
        graph,
        StubSynthesis(),
        readiness,
        StubBalancer(),
        logging.getLogger(__name__),
    )

    doc = exporter.export("AI")

    assert "Strong concept hub" in doc
    assert "Overall Readiness Score" in doc
