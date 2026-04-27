import logging

from src.interfaces.knowledge_graph import (
    ABCKnowledgeGraphProvider,
    EdgeData,
    KnowledgeGraphStats,
    NodeData,
)
from src.learning.perspective_balancer import PerspectiveBalancer
from src.learning.synthesis_engine import SynthesisEngine


class StubInterfaceGraph(ABCKnowledgeGraphProvider):
    def __init__(self) -> None:
        self._nodes = {
            "claim_balanced": NodeData(
                label="Quantum supremacy is achieved",
                node_type="claim",
                metadata={"domain": "science"},
            ),
            "claim_one_sided": NodeData(
                label="AI replaces entry-level jobs",
                node_type="claim",
                metadata={"domain": "economics"},
            ),
            "supporter_a": NodeData(label="Paper A", node_type="evidence"),
            "supporter_b": NodeData(label="Paper B", node_type="evidence"),
            "refuter_a": NodeData(label="Critique A", node_type="evidence"),
            "a": NodeData(label="a", node_type="concept", metadata={"content": "x"}),
            "b": NodeData(label="b", node_type="concept", metadata={"content": "x"}),
            "c": NodeData(label="c", node_type="concept", metadata={"content": "x"}),
        }

    def connect(self) -> bool:
        return True

    def disconnect(self) -> None:
        return None

    def is_connected(self) -> bool:
        return True

    def add_node(self, node_id: str, data: NodeData) -> None:
        return None

    def add_edge(self, edge_id: str, data: EdgeData) -> None:
        return None

    def get_node(self, node_id: str) -> NodeData | None:
        return self._nodes.get(node_id)

    def get_neighbors(self, node_id: str):
        if node_id == "a":
            yield (
                "b",
                EdgeData(
                    source="a",
                    target="b",
                    relation="SUPPORTS",
                    confidence=0.9,
                    weight=0.9,
                ),
            )
        elif node_id == "b":
            yield (
                "c",
                EdgeData(
                    source="b",
                    target="c",
                    relation="RELATES_TO",
                    confidence=0.8,
                    weight=0.8,
                ),
            )
        elif node_id == "supporter_a":
            yield (
                "claim_balanced",
                EdgeData(
                    source="supporter_a",
                    target="claim_balanced",
                    relation="SUPPORTS",
                    confidence=0.9,
                    weight=0.9,
                ),
            )
        elif node_id == "supporter_b":
            yield (
                "claim_one_sided",
                EdgeData(
                    source="supporter_b",
                    target="claim_one_sided",
                    relation="SUPPORTS",
                    confidence=0.8,
                    weight=0.8,
                ),
            )
        elif node_id == "refuter_a":
            yield (
                "claim_balanced",
                EdgeData(
                    source="refuter_a",
                    target="claim_balanced",
                    relation="REFUTES",
                    confidence=0.85,
                    weight=0.85,
                ),
            )

    def search_nodes(self, query: str, limit: int = 10):
        return iter(())

    def iter_nodes(self):
        return iter(self._nodes.items())

    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        if source_id == "a" and target_id == "c":
            return ["a", "b", "c"]
        return None

    def get_stats(self) -> KnowledgeGraphStats:
        return KnowledgeGraphStats(
            node_count=12,
            edge_count=20,
            node_types={"concept": 12},
            relation_types={"SUPPORTS": 1, "RELATES_TO": 1},
        )

    def save(self, path: str) -> None:
        return None

    def load(self, path: str) -> None:
        return None

    def clear(self) -> None:
        return None


def test_synthesis_engine_uses_interface_graph_path() -> None:
    engine = SynthesisEngine(StubInterfaceGraph(), logging.getLogger(__name__))

    chains = engine.find_inference_chains("a", "c")

    assert len(chains) == 1
    assert chains[0]["path"] == ["a", "b", "c"]
    assert chains[0]["confidence"] > 0


def test_perspective_balancer_uses_interface_graph_stats() -> None:
    balancer = PerspectiveBalancer(
        StubInterfaceGraph(),
        logging.getLogger(__name__),
    )

    report = balancer.assess_balance()

    assert report["metrics"]["total_claims_analyzed"] == 2
    assert report["metrics"]["balanced_claims"] == 1
    assert report["metrics"]["one_sided_claims"] == 1
    assert len(report["conflict_clusters"]) == 1
    assert report["conflict_clusters"][0]["topic"] == "Quantum supremacy is achieved"
