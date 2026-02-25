"""
Unit tests for the Synthesis Engine.

Tests inference chaining, knowledge gaps, and pattern discovery across the
abstract Knowledge Graph.

Author: Taylor (QA Engineer)
Phase: 4 — Synthesis Engine Validation Gate
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.learning.synthesis_engine import SynthesisEngine
from src.learning.knowledge_graph import Node, Edge


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_synthesis")


@pytest.fixture
def mock_kg():
    """Mock Knowledge Graph Provider returning fixed paths and nodes."""
    kg = MagicMock()
    kg.is_connected.return_value = True
    
    # Mock finding a path from 'A' to 'C' through 'B'
    kg.find_path.return_value = [
        ["Concept_A", "Concept_B", "Concept_C"]
    ]
    
    # Mock edges between nodes to test confidence calculus
    def get_edges_mock(source_id, target_id=None, relationship=None, direction="out"):
        if source_id == "Concept_A" and target_id == "Concept_B":
            return [Edge("e1", "Concept_A", "Concept_B", "LEADS_TO", {"weight": 0.9})]
        elif source_id == "Concept_B" and target_id == "Concept_C":
            return [Edge("e2", "Concept_B", "Concept_C", "CAUSES", {"weight": 0.8})]
        return []
        
    kg.get_edges = MagicMock(side_effect=get_edges_mock)
    
    # Mock stats for pattern/gap detection
    kg.get_graph_stats.return_value = {
        "nodes": 15,
        "edges": 30,
        "density": 0.14
    }
    
    return kg


@pytest.fixture
def engine(mock_kg, mock_logger):
    """Return a SynthesisEngine instance configured with mocked KG."""
    return SynthesisEngine(mock_kg, mock_logger)


# ──────────────────────────────────────────────
# Synthesis Engine Tests
# ──────────────────────────────────────────────

def test_find_inference_chains_calculates_confidence(engine, mock_kg):
    """
    Test that finding an inference chain correctly calculates compounded confidence.
    A ->(0.9)-> B ->(0.8)-> C should equal 0.72 confidence.
    """
    chains = engine.find_inference_chains("Concept_A", "Concept_C")
    
    assert len(chains) == 1
    chain = chains[0]
    
    # Verifying chain properties
    assert chain["length"] == 2
    assert chain["path"] == ["Concept_A", "Concept_B", "Concept_C"]
    assert chain["confidence"] == 0.720 # 0.9 * 0.8
    
    # Verify the textual reasoning representation
    assert "LEADS_TO" in chain["reasoning_chain"]
    assert "CAUSES" in chain["reasoning_chain"]


def test_find_inference_chains_disconnected_graph(engine, mock_kg):
    """Test safe handling when KG flag says it is offline."""
    mock_kg.is_connected.return_value = False
    assert engine.find_inference_chains("A", "B") == []


def test_find_inference_chains_missing_edge_penalty(engine, mock_kg):
    """
    Test confidence penalty if the structural path exists but explicit directional 
    edges fail to load (e.g. reverse relationship lookup).
    """
    # Override the mock to return no specific edges
    mock_kg.get_edges = MagicMock(return_value=[])
    
    chains = engine.find_inference_chains("Concept_A", "Concept_C")
    
    assert len(chains) == 1
    chain = chains[0]
    
    # 2 hops with missing edge metadata penalty (0.5 * 0.5)
    assert chain["confidence"] == 0.25 
    assert "->" in chain["reasoning_chain"] # Basic topology notation fallback


def test_detect_patterns(engine):
    """Test generating structural insights based on graph density metrics."""
    patterns = engine.detect_patterns("Cybersecurity")
    
    assert len(patterns) == 2 # 1 Community placeholder + 1 Density metric
    
    types = [p["type"] for p in patterns]
    assert "Community Cluster" in types
    assert "Network Density" in types
    
    # Verify density metric is correctly formatted into string
    density_insight = next(p for p in patterns if p["type"] == "Network Density")
    assert "0.1400" in density_insight["insight"]


def test_find_knowledge_gaps(engine):
    """Test identification of graph boundaries requiring further probing."""
    gaps = engine.find_knowledge_gaps()
    
    assert len(gaps) == 1
    assert "recommendation" in gaps[0]
    assert gaps[0]["priority"] == "High"
