"""
Unit tests for the Perspective Balancer.

Validates the detection of Support/Refute edge ratios around
specific claim nodes in the Knowledge Graph.

Author: Taylor (QA Engineer)
Phase: 5 — Evaluation Validation Gate
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.learning.perspective_balancer import PerspectiveBalancer
from src.learning.knowledge_graph import KnowledgeGraphProvider


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_perspective_balancer")


@pytest.fixture
def mock_kg_balanced():
    """Mock a graph with well-debated claims."""
    kg = MagicMock()
    kg.is_connected.return_value = True
    kg.get_graph_stats.return_value = {"nodes": 100}
    
    # We patch the private method since we're not running Neo4j Cypher in unit tests
    def extract_debated_mock():
        return [
            {
                "id": "claim_1",
                "label": "AI creates jobs",
                "support_count": 5,
                "refute_count": 4
            },
            {
                "id": "claim_2",
                "label": "Universal Basic Income is necessary",
                "support_count": 2,
                "refute_count": 2
            }
        ]
        
    return kg, extract_debated_mock


@pytest.fixture
def mock_kg_echo_chamber():
    """Mock a graph where claims only have one-sided evidence."""
    kg = MagicMock()
    kg.is_connected.return_value = True
    kg.get_graph_stats.return_value = {"nodes": 50}
    
    def extract_debated_mock():
        return [
            {
                "id": "claim_1",
                "label": "Coffee is healthy",
                "support_count": 12,
                "refute_count": 0
            },
            {
                "id": "claim_2",
                "label": "Sugar is completely toxic",
                "support_count": 8,
                "refute_count": 0
            }
        ]
        
    return kg, extract_debated_mock


# ──────────────────────────────────────────────
# Perspective Balancer Tests
# ──────────────────────────────────────────────

def test_assess_balance_flags_echo_chamber(mock_kg_echo_chamber, mock_logger):
    """Test that zero opposing evidence correctly flags the claim and domain."""
    kg, deb_mock = mock_kg_echo_chamber
    balancer = PerspectiveBalancer(kg, mock_logger)
    balancer._extract_debated_claims = deb_mock
    
    report = balancer.assess_balance()
    
    assert report["metrics"]["total_claims_analyzed"] == 2
    assert report["metrics"]["balanced_claims"] == 0
    assert report["metrics"]["one_sided_claims"] == 2
    
    # Ratio should be 0.0 because 0/2 claims are balanced
    assert report["metrics"]["balance_ratio"] == 0.0
    
    # Graph overall status should be ECHO_CHAMBER
    assert report["status"] == "ECHO_CHAMBER"
    
    # Recommendations should be specific to the missing side
    flagged = report["flagged_claims"]
    assert len(flagged) == 2
    assert "Critical/Refuting" in flagged[0]["recommendation"] # Because it has 12 supports


def test_assess_balance_recognizes_diverse_domain(mock_kg_balanced, mock_logger):
    """Test that a healthy mix of support and refutations yields DIVERSE status."""
    kg, deb_mock = mock_kg_balanced
    balancer = PerspectiveBalancer(kg, mock_logger)
    balancer._extract_debated_claims = deb_mock
    
    report = balancer.assess_balance()
    
    assert report["metrics"]["total_claims_analyzed"] == 2
    assert report["metrics"]["balanced_claims"] == 2
    assert report["metrics"]["one_sided_claims"] == 0
    
    # Ratio should be 1.0 because 2/2 claims are balanced
    assert report["metrics"]["balance_ratio"] == 1.0
    
    # Status
    assert report["status"] == "DIVERSE"


def test_disconnected_kg_handling(mock_logger):
    """Test gracefully handling the case where graph is unplugged."""
    kg = MagicMock()
    kg.is_connected.return_value = False
    
    balancer = PerspectiveBalancer(kg, mock_logger)
    report = balancer.assess_balance()
    
    assert report["metrics"]["total_claims_analyzed"] == 0
    assert report["status"] == "UNKNOWN"
