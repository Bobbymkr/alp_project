"""
Unit tests for the Knowledge Exporter.

Validates that graph metrics, insights, and balance reports are correctly
woven into a structured Markdown document.

Author: Taylor (QA Engineer)
Phase: 6 — Advisory Validation Gate
"""

import logging
import os
from unittest.mock import MagicMock

import pytest

from src.learning.knowledge_exporter import KnowledgeExporter
from src.learning.knowledge_graph import KnowledgeGraphProvider
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.domain_readiness import DomainReadiness
from src.learning.perspective_balancer import PerspectiveBalancer


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_knowledge_exporter")


@pytest.fixture
def exporter_setup(mock_logger):
    """Setup exporter with mocked dependencies returning fixed reports."""
    kg = MagicMock(spec=KnowledgeGraphProvider)
    synth = MagicMock(spec=SynthesisEngine)
    readiness = MagicMock(spec=DomainReadiness)
    balancer = MagicMock(spec=PerspectiveBalancer)
    
    # Mock Readiness Report
    readiness.assess.return_value = {
        "status": "MATURE",
        "scores": {"overall_readiness": 0.85},
        "metrics": {"node_count": 50, "edge_count": 100, "density": 0.2},
        "gaps": [{"type": "Low Coverage", "recommendation": "Read more history"}]
    }
    
    # Mock Synthesis Insights
    synth.detect_patterns.return_value = [
        {"type": "Trend", "insight": "AI growth is exponential", "confidence": 0.9}
    ]
    synth.find_knowledge_gaps.return_value = [
        {"type": "Contradiction Pocket", "recommendation": "Review safety vs capability arguments"}
    ]
    
    # Mock Balancer
    balancer.assess_balance.return_value = {
        "status": "ECHO_CHAMBER",
        "metrics": {"total_claims_analyzed": 5, "balance_ratio": 0.2},
        "flagged_claims": [
            {
                "label": "AI reduces human error",
                "status": "One-Sided",
                "support_count": 10,
                "refute_count": 0,
                "recommendation": "Find Critical/Refuting sources regarding: AI reduces human error"
            }
        ]
    }
    
    exporter = KnowledgeExporter(kg, synth, readiness, balancer, mock_logger)
    return exporter


# ──────────────────────────────────────────────
# Knowledge Exporter Tests
# ──────────────────────────────────────────────

def test_export_markdown_sections(exporter_setup):
    """Test that all required sections are present in the output Markdown."""
    exporter = exporter_setup
    
    report = exporter.export("Artificial Intelligence")
    
    # Check headers
    assert "# Sub-Agent Domain Report: Artificial Intelligence" in report
    assert "## 1. Domain Readiness & Architecture" in report
    assert "## 2. Key Insights & Synthesis" in report
    assert "## 3. Evidence Balance & Contradictions" in report
    assert "## 4. Knowledge Gaps & Next Steps" in report
    
    # Check variables were populated
    assert "`MATURE`" in report 
    assert "85.0%" in report # Overall readiness
    assert "AI growth is exponential" in report
    assert "ECHO_CHAMBER" in report
    
    # Check that the flagged claim and recommendations are present
    assert "AI reduces human error" in report
    assert "Read more history" in report
    assert "Review safety vs capability" in report


def test_export_empty_state_handling(exporter_setup):
    """Test safe handling when sub-systems return empty data."""
    exporter = exporter_setup
    
    # Override mocks to return empty lists/default dicts
    exporter.synthesis.detect_patterns.return_value = []
    exporter.synthesis.find_knowledge_gaps.return_value = []
    exporter.readiness.assess.return_value = {"gaps": []}
    exporter.balancer.assess_balance.return_value = {}
    
    report = exporter.export("Empty Domain")
    
    # The export should complete without raising KeyError and include fallback defaults
    assert "Unknown" in report or "0.0%" in report
    assert "No complex structural insights discovered yet." in report
    assert "Domain heavily mapped. No immediate critical gaps." in report


def test_export_to_file(exporter_setup, tmp_path):
    """Test that the file I/O works smoothly with the generated string."""
    exporter = exporter_setup
    
    # tmp_path is a built-in pytest fixture
    out_dir = str(tmp_path / "exports")
    
    filepath = exporter.export_to_file(out_dir, "AI Ethics")
    
    assert os.path.exists(filepath)
    assert filepath.endswith(".md")
    assert "ai_ethics" in filepath
    
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        assert "## 1. Domain Readiness" in content
