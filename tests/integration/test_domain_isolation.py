"""
Integration test for Domain Isolation.

Ensures that graphs built for Domain A (e.g., 'Medicine') do not
cross-pollinate or contaminate answers meant for Domain B ('Finance').

Author: Taylor (QA Engineer)
Phase: 8 — Integration Validation Gate
"""

import os
from unittest.mock import MagicMock

import pytest

from src.learning.graph_networkx import GraphNetworkX
from src.retriever.graph_retriever import GraphRetriever
from src.retriever.vector_store import VectorStore
from src.learning.synthesis_engine import SynthesisEngine


@pytest.fixture
def isolated_graph():
    """Setup a NetworkX graph containing two distinct datasets."""
    config = {"knowledge_graph": {"provider": "networkx"}, "database": {"persist_directory": "./data/test_isolation"}}
    logger = MagicMock()
    
    kg = GraphNetworkX(config, logger)
    
    # Ingest Medical
    kg.insert_node("Aspirin", "Drug", {"domain": "Medicine"})
    kg.insert_node("Headache", "Symptom", {"domain": "Medicine"})
    kg.insert_edge("Aspirin", "Headache", "TREATS", {"domain": "Medicine"})
    
    # Ingest Finance
    kg.insert_node("Bonds", "Asset", {"domain": "Finance"})
    kg.insert_node("Interest Rates", "Metric", {"domain": "Finance"})
    kg.insert_edge("Interest Rates", "Bonds", "INFLUENCES", {"domain": "Finance"})
    
    return kg


def test_domain_filtering_at_retrieval(isolated_graph):
    """Test that queries restricted to a domain cannot see other bounds."""
    mock_vector = MagicMock(spec=VectorStore)
    logger = MagicMock()
    synth = SynthesisEngine(isolated_graph, logger)
    
    retriever = GraphRetriever(isolated_graph, mock_vector, synth, logger)
    
    # Medical context query
    med_results = isolated_graph.search_nodes(query="Aspirin", domain="Medicine", limit=5)
    assert len(med_results) == 1
    assert med_results[0].id == "Aspirin"
    
    med_edges = isolated_graph.get_node_edges("Aspirin", domain="Medicine")
    assert len(med_edges) == 1
    assert med_edges[0].target_id == "Headache"
    
    # Medical query but accidentally in Finance domain
    med_in_fin = isolated_graph.search_nodes(query="Aspirin", domain="Finance", limit=5)
    assert len(med_in_fin) == 0 # Should return nothing! Isolation holding.
    
    fin_edges = isolated_graph.get_node_edges("Aspirin", domain="Finance")
    assert len(fin_edges) == 0
