from src.learning.graph_contracts import Edge as ContractEdge
from src.learning.graph_contracts import KnowledgeGraphProvider as ContractProvider
from src.learning.graph_contracts import Node as ContractNode
from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


def test_knowledge_graph_facade_reexports_legacy_contracts() -> None:
    assert Node is ContractNode
    assert Edge is ContractEdge
    assert KnowledgeGraphProvider is ContractProvider
