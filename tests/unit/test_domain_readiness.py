"""
Unit tests for Domain Readiness assessment.

Validates the heuristic scoring equations for concept coverage,
graph connectivity, and dynamic gap identification based on Neo4j/NetworkX stats.

Author: Taylor (QA Engineer)
Phase: 5 — Evaluation Validation Gate
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.learning.domain_readiness import DomainReadiness
from src.learning.knowledge_graph import KnowledgeGraphProvider


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_domain_readiness")


@pytest.fixture
def mock_sparse_kg():
    kg = MagicMock()
    kg.is_connected.return_value = True
    kg.get_graph_stats.return_value = {
        "nodes": 4,   # Sparse (under 20)
        "edges": 2,   # Disconnected
        "density": 0.1
    }
    return kg


@pytest.fixture
def mock_dense_kg():
    kg = MagicMock()
    kg.is_connected.return_value = True
    kg.get_graph_stats.return_value = {
        "nodes": 25,  # Mature coverage
        "edges": 45,  # Good connectivity (1.8 edges per node)
        "density": 0.4
    }
    return kg


# ──────────────────────────────────────────────
# Domain Readiness Tests
# ──────────────────────────────────────────────

def test_assess_sparse_graph(mock_sparse_kg, mock_logger):
    """Test that a small, disconnected graph yields poor readiness scores."""
    readiness = DomainReadiness(mock_sparse_kg, mock_logger)
    report = readiness.assess("Testing")
    
    assert report["domain"] == "Testing"
    assert report["status"] == "SPARSE"
    assert report["metrics"]["node_count"] == 4
    
    # 4/20 nodes = 0.2 coverage
    assert report["scores"]["concept_coverage"] == 0.2
    
    # Needs 1.5 average edges per node for perfect connectivity.
    # Currently 2 edges for 4 nodes = 0.5 avg degree.
    # 0.5 / 3.0 = 0.1666 connectivity score.
    assert round(report["scores"]["connectivity"], 2) == 0.33 # (4 * 2) = 1.0 avg / 3.0
    
    # Overall = (0.2 * 0.4) + (0.33 * 0.6) = 0.08 + 0.2 = ~0.28
    assert report["scores"]["overall_readiness"] < 0.5
    
    # Test gap generation
    assert len(report["gaps"]) >= 1
    assert any("Low Coverage" in g["type"] for g in report["gaps"])


def test_assess_dense_graph(mock_dense_kg, mock_logger):
    """Test that a large, heavily connected graph yields a MATURE status."""
    readiness = DomainReadiness(mock_dense_kg, mock_logger)
    report = readiness.assess()
    
    assert report["status"] == "MATURE"
    assert report["scores"]["concept_coverage"] == 1.0 # Maxed out at 20+ nodes
    
    # 45 edges * 2 / 25 nodes = 3.6 avg degree. Maxes out connectivity.
    assert report["scores"]["connectivity"] == 1.0
    
    assert report["scores"]["overall_readiness"] == 1.0
    
    # No major functional gaps should trigger purely on density
    assert len(report["gaps"]) == 0


def test_disconnected_kg_handling(mock_logger):
    """Test gracefully handling the case where graph is unplugged."""
    kg = MagicMock()
    kg.is_connected.return_value = False
    
    readiness = DomainReadiness(kg, mock_logger)
    report = readiness.assess()
    
    assert report["scores"]["overall_readiness"] == 0.0
    assert "Disconnected" in report["gaps"][0]["type"]
    assert report["status"] == "SPARSE"
