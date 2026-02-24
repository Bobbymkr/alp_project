"""
Unit tests for Knowledge Graph implementations.

Author: Taylor (QA Engineer)
Phase: 2 — Knowledge Graph Validation Gate
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from src.learning.knowledge_graph import Edge, Node
from src.learning.graph_networkx import GraphNetworkX


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdirname:
        yield tmpdirname


@pytest.fixture
def nx_config(temp_dir):
    return {
        "paths": {"data_dir": temp_dir}
    }


@pytest.fixture
def nx_graph(nx_config):
    logger = MagicMock()
    graph = GraphNetworkX(nx_config, logger)
    graph.connect()
    yield graph
    graph.disconnect()


@pytest.fixture
def sample_nodes():
    return [
        Node(id="n1", label="Node 1", type="Concept", properties={"score": 0.9}),
        Node(id="n2", label="Node 2", type="Person", properties={"age": 30}),
        Node(id="n3", label="Node 3", type="Entity", properties={"active": True})
    ]


@pytest.fixture
def sample_edges():
    return [
        Edge(source_id="n1", target_id="n2", relationship="AFFECTS", properties={"weight": 1.0}),
        Edge(source_id="n2", target_id="n3", relationship="KNOWS", properties={"since": 2020}),
    ]


# ──────────────────────────────────────────────
# GraphNetworkX Tests
# ──────────────────────────────────────────────

def test_nx_connect_disconnect(nx_config):
    """Test connection state management."""
    logger = MagicMock()
    graph = GraphNetworkX(nx_config, logger)
    
    assert graph.is_connected() is False
    assert graph.connect() is True
    assert graph.is_connected() is True
    
    graph.disconnect()
    assert graph.is_connected() is False
    
    # Verify file was created on disconnect
    assert os.path.exists(graph.persist_path)


def test_nx_add_get_node(nx_graph, sample_nodes):
    """Test adding and retrieving nodes."""
    node = sample_nodes[0]
    
    assert nx_graph.add_node(node) is True
    
    retrieved = nx_graph.get_node(node.id)
    assert retrieved is not None
    assert retrieved.id == node.id
    assert retrieved.label == node.label
    assert retrieved.type == node.type
    assert retrieved.properties.get("score") == 0.9
    
    # Non-existent node
    assert nx_graph.get_node("invalid_id") is None


def test_nx_delete_node(nx_graph, sample_nodes):
    """Test deleting nodes."""
    node = sample_nodes[0]
    nx_graph.add_node(node)
    
    assert nx_graph.delete_node(node.id) is True
    assert nx_graph.get_node(node.id) is None
    
    # Deleting non-existent node returns False
    assert nx_graph.delete_node("invalid_id") is False


def test_nx_add_get_edge(nx_graph, sample_nodes, sample_edges):
    """Test adding and retrieving edges."""
    for n in sample_nodes:
        nx_graph.add_node(n)
        
    edge = sample_edges[0]
    assert nx_graph.add_edge(edge) is True
    
    # Get by source and target
    edges = nx_graph.get_edges(source_id=edge.source_id, target_id=edge.target_id)
    assert len(edges) == 1
    assert edges[0].relationship == edge.relationship
    assert edges[0].properties.get("weight") == 1.0


def test_nx_implicit_node_creation(nx_graph, sample_edges):
    """Test that adding an edge creates nodes if they don't exist."""
    edge = sample_edges[0]
    assert nx_graph.add_edge(edge) is True
    
    # Verify nodes were created
    n1 = nx_graph.get_node(edge.source_id)
    n2 = nx_graph.get_node(edge.target_id)
    
    assert n1 is not None
    assert n2 is not None
    assert n1.type == "Unknown"


def test_nx_delete_edge(nx_graph, sample_edges):
    """Test deleting specific edges."""
    edge = sample_edges[0]
    nx_graph.add_edge(edge)
    
    assert nx_graph.delete_edge(edge.source_id, edge.target_id, edge.relationship) is True
    
    edges = nx_graph.get_edges(source_id=edge.source_id, target_id=edge.target_id)
    assert len(edges) == 0


def test_nx_get_neighbors(nx_graph, sample_nodes, sample_edges):
    """Test finding neighbors (1-hop)."""
    for n in sample_nodes:
        nx_graph.add_node(n)
    for e in sample_edges:
        nx_graph.add_edge(e)
        
    # n2 should be connected to n1 (incoming) and n3 (outgoing)
    neighbors = nx_graph.get_neighbors("n2", depth=1)
    
    assert "nodes" in neighbors
    assert "links" in neighbors
    
    # The ego graph for n2 includes itself, n1, and n3
    assert len(neighbors["nodes"]) == 3
    assert len(neighbors["links"]) == 2


def test_nx_find_path(nx_graph, sample_nodes, sample_edges):
    """Test finding simple paths."""
    for n in sample_nodes:
        nx_graph.add_node(n)
    for e in sample_edges:
        nx_graph.add_edge(e)
        
    # Path from n1 to n3 goes through n2
    paths = nx_graph.find_path("n1", "n3")
    
    assert len(paths) == 1
    assert paths[0] == ["n1", "n2", "n3"]


def test_nx_graph_stats(nx_graph, sample_nodes, sample_edges):
    """Test getting accurate graph statistics."""
    for n in sample_nodes:
        nx_graph.add_node(n)
        
    assert nx_graph.add_edge(sample_edges[0]) is True
        
    stats = nx_graph.get_graph_stats()
    assert stats["connected"] is True
    assert stats["nodes"] == 3
    assert stats["edges"] == 1


# ──────────────────────────────────────────────
# GraphNeo4j Tests (Skipped visually via mocking)
# ──────────────────────────────────────────────
# In a real environment, Neo4j tests require a mock DB or testcontainer.
# For validation, NetworkX serves as the fundamental graph logic test.
