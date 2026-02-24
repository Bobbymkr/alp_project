"""
Unit tests for the Goal Decomposer.

Author: Taylor (QA Engineer)
Phase: 3 — Agent Loop Validation Gate
"""

import json
import logging
from unittest.mock import MagicMock, patch

import pytest

from src.learning.goal_decomposer import GoalDecomposer
from src.chat.generator import LegacyGenerator


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_goal_decomposer")


@pytest.fixture
def mock_config():
    return {
        "llm": {"provider": "legacy"} # Uses LegacyGenerator mock
    }


@pytest.fixture
@patch("src.learning.goal_decomposer.create_generator")
def decomposer(mock_create_generator, mock_config, mock_logger):
    """Return a Decomposer with a mocked generator."""
    mock_gen = MagicMock(spec=LegacyGenerator)
    mock_gen.initialize.return_value = True
    
    # Configure the factory to return our mock generator
    mock_create_generator.return_value = mock_gen
    
    decomp = GoalDecomposer(mock_config, mock_logger)
    return decomp, mock_gen


# ──────────────────────────────────────────────
# Goal Decomposer Tests
# ──────────────────────────────────────────────

def test_decomposer_initialization(mock_config, mock_logger):
    """Test standard initialization."""
    with patch("src.learning.goal_decomposer.create_generator") as factory:
        mock_gen = MagicMock()
        mock_gen.initialize.return_value = True
        factory.return_value = mock_gen
        
        decomp = GoalDecomposer(mock_config, mock_logger)
        assert decomp.generator == mock_gen
        mock_gen.initialize.assert_called_once()


def test_decompose_valid_json_response(decomposer):
    """Test decomposing a topic when LLM returns clean JSON array."""
    decomp, mock_gen = decomposer
    
    # Mock LLM response
    topic = "Quantum Computing"
    expected_list = ["Qubits", "Entanglement", "Error Correction"]
    mock_gen.generate_answer.return_value = json.dumps(expected_list)
    
    result = decomp.decompose(topic)
    
    assert len(result) == 3
    assert result == expected_list
    
    # Verify exact prompt sent
    mock_gen.generate_answer.assert_called_once()
    args = mock_gen.generate_answer.call_args[1]
    assert topic in args["prompt"]
    assert "JSON array" in args["system_prompt"]


def test_decompose_markdown_braced_response(decomposer):
    """Test parsing logic when LLM wraps array in markdown or text."""
    decomp, mock_gen = decomposer
    
    # Mock messy LLM response
    messy_response = '''
    Here are the subtopics you requested:
    ```json
    ["Topic A", "Topic B"]
    ```
    Good luck!
    '''
    mock_gen.generate_answer.return_value = messy_response
    
    result = decomp.decompose("Test Topic")
    
    assert len(result) == 2
    assert "Topic A" in result
    assert "Topic B" in result


def test_decompose_empty_or_invalid_topic(decomposer):
    """Test handling of empty string or whitespace."""
    decomp, mock_gen = decomposer
    
    assert decomp.decompose("") == []
    assert decomp.decompose("   ") == []
    mock_gen.generate_answer.assert_not_called()


def test_decompose_failsafe_fallback(decomposer, mock_logger):
    """Test fallback when LLM output is completely unparseable."""
    decomp, mock_gen = decomposer
    
    mock_gen.generate_answer.return_value = "I am an AI and I cannot do this."
    
    result = decomp.decompose("Cryptography")
    
    # Should fallback to the 'Fundamentals of...' generic strategy
    assert len(result) == 1
    assert "Fundamentals of Cryptography" in result


def test_generate_recommendations(decomposer):
    """Test the generation of multi-perspective search queries."""
    decomp, _ = decomposer
    
    sub_topics = ["Topic 1", "Topic 2"]
    recs = decomp.generate_recommendations(sub_topics)
    
    # 2 topics * 2 perspectives (Foundational, Critical)
    assert len(recs) == 4
    
    # Verify Top 1
    t1_recs = [r for r in recs if r["sub_topic"] == "Topic 1"]
    assert len(t1_recs) == 2
    
    perspectives = [r["perspective"] for r in t1_recs]
    assert "Foundational" in perspectives
    assert "Critical" in perspectives
    
    # Verify query text strings contain the topic
    for r in t1_recs:
        assert "Topic 1" in r["query"]


def test_generator_exception_handling(decomposer):
    """Test handling LLM timeout or exception."""
    decomp, mock_gen = decomposer
    
    mock_gen.generate_answer.side_effect = Exception("API Timeout")
    
    result = decomp.decompose("API Failure Test")
    
    assert len(result) == 2
    assert "Introduction to API Failure Test" in result
    assert "Advanced API Failure Test" in result
