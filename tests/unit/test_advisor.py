"""
Unit tests for the Advisory Engine.

Tests the logic that synthesizes facts and evidence from the Retriever
into a formal three-tier recommendation (Evidence-Based, Inferred, Unknown).

Author: Taylor (QA Engineer)
Phase: 6 — Advisory Validation Gate
"""

import logging
from unittest.mock import MagicMock, patch
import json

import pytest

from src.advisor import Advisor
from src.retriever.graph_retriever import GraphRetriever
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.perspective_balancer import PerspectiveBalancer
from src.chat.generator import LegacyGenerator


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_advisor")


@pytest.fixture
def mock_config():
    return {"llm": {"provider": "legacy"}}


@pytest.fixture
def mock_retriever():
    retriever = MagicMock(spec=GraphRetriever)
    # Mocking standard evidence retrieval
    retriever.retrieve.return_value = [
        {"content": "AI is expected to displace 10 million jobs by 2030."},
        {"content": "However, AI will also create 12 million new specialized roles."}
    ]
    return retriever


@pytest.fixture
def mock_synthesis():
    synth = MagicMock(spec=SynthesisEngine)
    synth.detect_patterns.return_value = [
        {"type": "Trend", "insight": "Job displacement vs creation is highly debated.", "confidence": 0.8}
    ]
    return synth


@pytest.fixture
def mock_balancer():
    balancer = MagicMock(spec=PerspectiveBalancer)
    balancer.assess_balance.return_value = {
        "status": "DIVERSE",
        "metrics": {"balance_ratio": 0.5}
    }
    return balancer


@pytest.fixture
@patch("src.advisor.create_generator")
def advisor_setup(mock_create_generator, mock_config, mock_retriever, mock_synthesis, mock_balancer, mock_logger):
    """Setup advisor with a mocked LLM to simulate structured JSON responses."""
    mock_gen = MagicMock(spec=LegacyGenerator)
    mock_gen.initialize.return_value = True
    
    # Simulate the LLM parsing the evidence into EVIDENCE_BASED tier
    def mock_generate(prompt, sys_prompt):
        if "jobs" in prompt.lower():
            return json.dumps({
                "tier": "EVIDENCE_BASED",
                "conclusion": "AI will shift the job market rather than strictly destroy it.",
                "supporting_points": ["Creates 12m jobs"],
                "refuting_points": ["Displaces 10m jobs"]
            })
        if "moon" in prompt.lower(): # Test unrelated query
             return json.dumps({
                "tier": "UNKNOWN",
                "conclusion": "No evidence available.",
                "supporting_points": [],
                "refuting_points": []
            })
        return "{}"
        
    mock_gen.generate_answer.side_effect = mock_generate
    mock_create_generator.return_value = mock_gen
    
    advisor = Advisor(mock_config, mock_retriever, mock_synthesis, mock_balancer, mock_logger)
    return advisor, mock_retriever


# ──────────────────────────────────────────────
# Advisor Tests
# ──────────────────────────────────────────────

def test_analyze_decision_evidence_based(advisor_setup):
    """Test standard evaluation where retrieving context matches the claim."""
    advisor, mock_retriever = advisor_setup
    
    report = advisor.analyze_decision("AI will destroy all jobs")
    
    assert report["claim"] == "AI will destroy all jobs"
    assert report["evaluation_tier"] == "EVIDENCE_BASED"
    
    # Check that both support and refute evidence was flattened into the list
    assert "Creates 12m jobs" in report["evidence"]
    assert "Displaces 10m jobs" in report["evidence"]


def test_analyze_decision_unknown(advisor_setup):
    """Test evaluation where retriever fails to find relevant context."""
    advisor, mock_retriever = advisor_setup
    
    # Simulate empty retrieval
    mock_retriever.retrieve.return_value = []
    
    report = advisor.analyze_decision("Is the moon made of cheese?")
    
    assert report["evaluation_tier"] == "UNKNOWN"
    assert "no data in the system" in report["conclusion"].lower()
    assert len(report["evidence"]) == 0


def test_generate_insights(advisor_setup):
    """Test proactive insight generation mapping from synthesis engine."""
    advisor, _ = advisor_setup
    
    insights = advisor.generate_insights("Economics")
    
    assert len(insights) == 1
    assert insights[0]["type"] == "Trend"
    assert "highly debated" in insights[0]["description"]
    assert insights[0]["confidence"] == 0.8


def test_llm_failure_handling(advisor_setup, mock_logger):
    """Test graceful fallback if the LLM fails to output valid JSON."""
    advisor, mock_retriever = advisor_setup
    
    # Break the generator
    advisor.generator.generate_answer.side_effect = Exception("LLM Timeout")
    
    report = advisor.analyze_decision("AI affects jobs", "Tech")
    
    # Should fallback to INFERRED since we DO have context, but LLM failed to synthesize
    assert report["evaluation_tier"] == "INFERRED"
    assert "synthesis failed" in report["conclusion"]
    assert len(report["evidence"]) > 0 # We pass back the raw text extracts
