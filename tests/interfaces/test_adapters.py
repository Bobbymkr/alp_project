import json
from pathlib import Path

from src.interfaces.adapters import (
    ChromaCollectionVectorStoreAdapter,
    LegacyKnowledgeGraphAdapter,
    OllamaLLMClientAdapter,
)
from src.interfaces.knowledge_graph import EdgeData, NodeData
from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


class FakeKnowledgeGraphProvider(KnowledgeGraphProvider):
    def __init__(self) -> None:
        super().__init__()
        self.connected = False
        self.nodes: dict[str, Node] = {}
        self.edges: list[Edge] = []

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False

    def is_connected(self) -> bool:
        return self.connected

    def clear(self) -> None:
        self.nodes.clear()
        self.edges.clear()

    def add_node(self, node: Node) -> bool:
        self.nodes[node.id] = node
        return True

    def get_node(self, node_id: str) -> Node | None:
        return self.nodes.get(node_id)

    def delete_node(self, node_id: str) -> bool:
        self.nodes.pop(node_id, None)
        self.edges = [
            edge
            for edge in self.edges
            if edge.source_id != node_id and edge.target_id != node_id
        ]
        return True

    def add_edge(self, edge: Edge) -> bool:
        self.edges.append(edge)
        return True

    def get_edges(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        relationship: str | None = None,
    ) -> list[Edge]:
        output = self.edges
        if source_id is not None:
            output = [edge for edge in output if edge.source_id == source_id]
        if target_id is not None:
            output = [edge for edge in output if edge.target_id == target_id]
        if relationship is not None:
            output = [edge for edge in output if edge.relationship == relationship]
        return output

    def delete_edge(self, source_id: str, target_id: str, relationship: str) -> bool:
        before = len(self.edges)
        self.edges = [
            edge
            for edge in self.edges
            if not (
                edge.source_id == source_id
                and edge.target_id == target_id
                and edge.relationship == relationship
            )
        ]
        return len(self.edges) != before

    def get_neighbors(self, node_id: str, depth: int = 1) -> dict[str, list[dict[str, str]]]:
        nodes = []
        links = []
        for edge in self.edges:
            if edge.source_id != node_id:
                continue
            target = self.nodes[edge.target_id]
            nodes.append(
                {
                    "id": target.id,
                    "label": target.label,
                    "type": target.type,
                }
            )
            links.append(
                {
                    "source": edge.source_id,
                    "target": edge.target_id,
                    "relationship": edge.relationship,
                    **edge.properties,
                }
            )
        return {"nodes": nodes, "links": links}

    def find_path(
        self, start_node_id: str, end_node_id: str, max_depth: int = 3
    ) -> list[list[str]]:
        if any(
            edge.source_id == start_node_id and edge.target_id == end_node_id
            for edge in self.edges
        ):
            return [[start_node_id, end_node_id]]
        return []

    def get_graph_stats(self) -> dict[str, int]:
        return {"nodes": len(self.nodes), "edges": len(self.edges)}

    def export_graph(self) -> dict[str, list[dict[str, str]]]:
        return {
            "nodes": [
                {
                    "id": node.id,
                    "label": node.label,
                    "type": node.type,
                    **node.properties,
                }
                for node in self.nodes.values()
            ],
            "links": [
                {
                    "source": edge.source_id,
                    "target": edge.target_id,
                    "relationship": edge.relationship,
                    **edge.properties,
                }
                for edge in self.edges
            ],
        }


class FakeOllamaClient:
    def __init__(self) -> None:
        self.model_name = "phi3:mini"
        self.temperature = 0.2
        self.max_tokens = 128
        self.timeout_seconds = 10
        self.base_url = "http://localhost:11434"
        self.api_key = None

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        return f"{model}|{system_prompt}|{prompt}"

    def embed(self, texts: list[str], model: str | None = None) -> list[list[float]]:
        return [[0.1, 0.2, 0.3] for _ in texts]

    def list_models(self) -> list[dict[str, str]]:
        return [{"name": "phi3:mini"}, {"name": "llama3:8b"}]

    def is_model_available(self, model: str | None = None) -> bool:
        return model in (None, "phi3:mini", "llama3:8b")


class FakeCollection:
    def __init__(self) -> None:
        self.name = "test_collection"
        self.add_calls = []
        self.delete_calls = []
        self.query_calls = []
        self.documents = {
            "ids": ["chunk-1"],
            "documents": ["alpha document"],
            "metadatas": [{"source_file": "alpha.md", "page_number": "1"}],
        }

    def add(self, **kwargs) -> None:
        self.add_calls.append(kwargs)

    def query(self, **kwargs) -> dict[str, list[list[object]]]:
        self.query_calls.append(kwargs)
        return {
            "ids": [["chunk-1"]],
            "documents": [["alpha document"]],
            "metadatas": [[{"source_file": "alpha.md", "page_number": "1"}]],
            "distances": [[0.12]],
        }

    def delete(self, **kwargs) -> None:
        self.delete_calls.append(kwargs)

    def get(self) -> dict[str, list[object]]:
        return self.documents

    def count(self) -> int:
        return len(self.documents["ids"])


def test_legacy_knowledge_graph_adapter_round_trip(tmp_path: Path) -> None:
    provider = FakeKnowledgeGraphProvider()
    adapter = LegacyKnowledgeGraphAdapter(provider)

    assert adapter.connect() is True
    adapter.add_node(
        "doc-1",
        NodeData(
            label="Doc 1",
            node_type="Document",
            source_file="alpha.md",
            metadata={"topic": "alpha"},
        ),
    )
    adapter.add_node("chunk-1", NodeData(label="Chunk 1", node_type="Chunk"))
    adapter.add_edge(
        "edge-1",
        EdgeData(
            source="doc-1",
            target="chunk-1",
            relation="CONTAINS",
            confidence=0.9,
        ),
    )

    node = adapter.get_node("doc-1")
    assert node is not None
    assert node.label == "Doc 1"
    assert node.metadata == {"topic": "alpha"}
    assert list(adapter.get_neighbors("doc-1"))[0][0] == "chunk-1"
    assert adapter.shortest_path("doc-1", "chunk-1") == ["doc-1", "chunk-1"]
    assert adapter.get_stats().edge_count == 1

    save_path = tmp_path / "graph.json"
    adapter.save(str(save_path))
    payload = json.loads(save_path.read_text(encoding="utf-8"))
    assert payload["nodes"][0]["id"] == "doc-1"

    provider.clear()
    adapter.load(str(save_path))
    assert provider.get_node("doc-1") is not None


def test_ollama_llm_client_adapter_maps_generate_and_embed() -> None:
    adapter = OllamaLLMClientAdapter(FakeOllamaClient())

    response = adapter.generate(
        "hello",
        system_prompt="be brief",
    )

    assert response.text == "phi3:mini|be brief|hello"
    assert response.model == "phi3:mini"
    assert adapter.embed("hello") == [0.1, 0.2, 0.3]
    assert adapter.list_models() == ["phi3:mini", "llama3:8b"]
    assert adapter.is_model_available("phi3:mini") is True


def test_chroma_collection_vector_store_adapter_search_and_add() -> None:
    collection = FakeCollection()
    adapter = ChromaCollectionVectorStoreAdapter(collection, collection_name="kb")

    ids = adapter.add_texts(
        texts=["alpha document"],
        embeddings=[[0.1, 0.2]],
        metadatas=[{"source_file": "alpha.md"}],
        ids=["chunk-1"],
    )

    assert ids == ["chunk-1"]
    results = adapter.search_by_text("alpha", k=1)
    assert len(results) == 1
    assert results[0].text == "alpha document"
    assert results[0].metadata == {"source_file": "alpha.md", "page_number": "1"}
    assert adapter.get_collection_stats() == {"document_count": 1}
