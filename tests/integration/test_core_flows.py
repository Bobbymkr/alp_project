import hashlib
import logging
from unittest.mock import patch

from src.advisor import Advisor
from src.interfaces.knowledge_graph import (
    ABCKnowledgeGraphProvider,
    EdgeData,
    KnowledgeGraphStats,
    NodeData,
)
from src.learning.perspective_balancer import PerspectiveBalancer
from src.learning.synthesis_engine import SynthesisEngine
from src.retriever.document_tree_builder import DocumentTreeBuilder
from src.retriever.hierarchical_retriever import TreeReasoningRetriever


class RecordingInterfaceGraph(ABCKnowledgeGraphProvider):
    def __init__(self) -> None:
        self.connected = True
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
        results = []
        for node in self.nodes.values():
            if query.lower() in node.label.lower():
                results.append(node)
            if len(results) >= limit:
                break
        return iter(results)

    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        queue: list[tuple[str, list[str]]] = [(source_id, [source_id])]
        visited = {source_id}
        while queue:
            current, path = queue.pop(0)
            if current == target_id:
                return path
            for neighbor_id, _ in self.get_neighbors(current):
                if neighbor_id not in visited:
                    visited.add(neighbor_id)
                    queue.append((neighbor_id, path + [neighbor_id]))
        return None

    def get_stats(self) -> KnowledgeGraphStats:
        relation_types: dict[str, int] = {}
        for _, edge in self.edges:
            relation_types[edge.relation] = relation_types.get(edge.relation, 0) + 1

        node_types: dict[str, int] = {}
        for node in self.nodes.values():
            node_types[node.node_type] = node_types.get(node.node_type, 0) + 1

        return KnowledgeGraphStats(
            node_count=len(self.nodes),
            edge_count=len(self.edges),
            node_types=node_types,
            relation_types=relation_types,
        )

    def save(self, path: str) -> None:
        return None

    def load(self, path: str) -> None:
        return None

    def clear(self) -> None:
        self.nodes.clear()
        self.edges.clear()


class StubGenerator:
    def initialize(self) -> bool:
        return True

    def generate_answer(self, prompt: str, system_prompt: str | None = None) -> str:
        return (
            '{"tier": "EVIDENCE_BASED", '
            '"conclusion": "The claim is directly supported by stored evidence.", '
            '"supporting_points": ["Fact A supports the claim."], '
            '"refuting_points": []}'
        )


class StubRetriever:
    def retrieve(self, query: str, top_k: int = 5):
        return [
            {"content": "Fact A supports the claim."},
            {"content": "Fact B adds context."},
        ]


def _seed_reasoning_graph() -> RecordingInterfaceGraph:
    graph = RecordingInterfaceGraph()
    for node_id in ["a", "b", "c"]:
        graph.add_node(
            node_id,
            NodeData(label=node_id.upper(), node_type="concept", metadata={"content": node_id}),
        )
    for node_id in range(4, 13):
        graph.add_node(
            f"extra-{node_id}",
            NodeData(label=f"Extra {node_id}", node_type="concept", metadata={"content": "x"}),
        )
    graph.add_edge(
        "a:SUPPORTS:b",
        EdgeData(source="a", target="b", relation="SUPPORTS", confidence=0.9, weight=0.9),
    )
    graph.add_edge(
        "b:RELATES_TO:c",
        EdgeData(source="b", target="c", relation="RELATES_TO", confidence=0.8, weight=0.8),
    )
    return graph


def test_document_tree_builder_and_tree_retriever_share_chunk_relation() -> None:
    graph = RecordingInterfaceGraph()
    logger = logging.getLogger(__name__)

    builder = DocumentTreeBuilder(graph, logger)
    source_file = "docs/sample.pdf"
    ok = builder.build_tree(
        [
            {"content": "Chunk one body", "metadata": {"source_type": "text", "page_number": 1}},
            {"content": "Chunk two body", "metadata": {"source_type": "text", "page_number": 2}},
        ],
        source_file,
    )

    assert ok is True

    with patch("src.retriever.hierarchical_retriever.create_generator", return_value=StubGenerator()):
        retriever = TreeReasoningRetriever({}, graph, logger)

    doc_id = f"doc_{hashlib.md5(source_file.encode()).hexdigest()[:12]}"
    chunks = retriever._get_document_chunks(doc_id)

    assert len(chunks) == 2
    assert chunks[0]["page_number"] == 1
    assert chunks[1]["page_number"] == 2


def test_advisor_flow_with_interface_graph_returns_structured_decision_and_insights() -> None:
    graph = _seed_reasoning_graph()
    logger = logging.getLogger(__name__)
    synthesis = SynthesisEngine(graph, logger)
    balancer = PerspectiveBalancer(graph, logger)

    with patch("src.advisor.create_generator", return_value=StubGenerator()):
        advisor = Advisor({}, StubRetriever(), synthesis, balancer, logger)

    result = advisor.analyze_decision("Claim under review", domain="general")
    insights = advisor.generate_insights("general")

    assert result["evaluation_tier"] == "EVIDENCE_BASED"
    assert "directly supported" in result["conclusion"]
    assert result["evidence"] == ["Fact A supports the claim."]
    assert any(insight["type"] == "Community Cluster" for insight in insights)
