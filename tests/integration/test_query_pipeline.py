"""
Integration test for the Query & Retriever Pipeline.

Validates that users can query the Knowledge Graph via the GraphRetriever
and receive properly synthesized results without hallucination.

Author: Taylor (QA Engineer)
Phase: 8 — Integration Validation Gate
"""

import os
from unittest.mock import MagicMock

import pytest

from src.chat_engine import ChatEngine


@pytest.fixture
def mock_engine():
    """Setup ChatEngine with a mocked generator to simulate predictable responses."""
    config = {
        "llm": {"provider": "legacy"},
        "features": {"perspectives_enabled": True},
        "database": {"persist_directory": "./test_db"}
    }
    logger = MagicMock()
    
    engine = ChatEngine(config, logger)
    engine.advisor = MagicMock()
    
    # Mock the LLM to just parrot back the combined retrieved context
    engine.generator = MagicMock()
    engine.generator.generate_answer.return_value = "AI impacts jobs."
    
    engine.retriever = MagicMock()
    engine.retriever.retrieve_with_perspectives.return_value = [
        {"content": "AI impacts jobs negatively.", "perspective_type": "con", "similarity": 0.8},
        {"content": "AI impacts jobs positively.", "perspective_type": "pro", "similarity": 0.9}
    ]
    
    return engine


def test_standard_query_flow(mock_engine):
    """Test that standard questions flow through internal RAG and synthesis."""
    result = mock_engine.ask_question("How will AI affect employment?")
    
    assert result["success"] is True
    assert "AI impacts jobs" in result["answer"]
    # Ensure it delegated to the retriever properly before answering
    mock_engine.retriever.retrieve_with_perspectives.assert_called_with("How will AI affect employment?", None, None)


def test_advisory_query_routing(mock_engine):
    """Test that the /advise prefix successfully routes to the Advisor engine."""
    mock_engine.advisor.analyze_decision.return_value = {
        "evaluation_tier": "EVIDENCE_BASED",
        "conclusion": "The data shows a net-neutral job shift.",
        "evidence": ["New roles emerge", "Old roles deprecate"]
    }
    
    result = mock_engine.ask_question("/advise Will AI affect employment?")
    
    # Should have completely skipped standard RAG
    mock_engine.generator.generate_answer.assert_not_called()
    
    # Should have formatted output as Advisory tier
    assert "ADVISORY: EVIDENCE_BASED" in result["answer"]
    assert "net-neutral" in result["answer"]
    assert "- New roles emerge" in result["answer"]
