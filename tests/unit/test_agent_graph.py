"""
Unit tests for the LangGraph Orchestrator (AgentGraph).

Author: Taylor (QA Engineer)
Phase: 3 — Agent Loop Validation Gate
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.learning.agent_graph import AgentGraph


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_agent_graph")


@pytest.fixture
def mock_config():
    return {"knowledge_graph": {"provider": "networkx"}}


@pytest.fixture
def mock_decomposer():
    """Mock decomposer to simulate LLM sub-topic breakdown."""
    decomposer = MagicMock()
    decomposer.decompose.return_value = ["Topic 1", "Topic 2"]
    return decomposer


@pytest.fixture
def agent(mock_config, mock_logger, mock_decomposer):
    """Return an AgentGraph instance configured with mocks."""
    return AgentGraph(mock_config, mock_logger, mock_decomposer)


# ──────────────────────────────────────────────
# StateGraph Tests
# ──────────────────────────────────────────────

def test_graph_initialization(agent):
    """Test that the graph compiles and can be invoked."""
    assert agent.graph is not None
    assert agent.memory is not None


def test_start_learning_execution_flow(agent, mock_decomposer):
    """
    Test the happy path from starting a goal until it hits the first
    wait state (await_sources).
    """
    goal_id = "test-goal-123"
    topic = "Machine Learning"
    
    # Run graph until it pauses
    result = agent.start_learning(goal_id, topic)
    
    # Asserting final state at the pause point
    assert result["goal_id"] == goal_id
    assert result["topic"] == topic
    assert result["status"] == "awaiting_sources"
    
    # Verify sub-topics were populated via the mock decomposer
    assert len(result["sub_topics"]) == 2
    mock_decomposer.decompose.assert_called_once_with(topic)
    
    # Verify recommendations were generated
    assert len(result["recommendations"]) == 4 # 2 for Topic 1 (F, C), 2 for Topic 2 (F, C)
    
    # Verify state saved in checkpoint
    config = {"configurable": {"thread_id": goal_id}}
    saved_state = agent.graph.get_state(config)
    assert saved_state.values["status"] == "awaiting_sources"


def test_provide_sources_to_resume_execution(agent):
    """Test providing sources resumes graph execution and processes them."""
    goal_id = "test-resume-456"
    
    # First, get the graph into the awaited state
    agent.start_learning(goal_id, "Testing Frameworks")
    
    # Define sources to provide
    new_sources = [
        {"filename": "pytest_guide.md", "content": "Pytest is great."},
        {"filename": "unittest_docs.pdf", "content": "Unittest is standard."}
    ]
    
    # Mock assess_readiness to force an immediate exit (score >= 0.8)
    original_assess = agent.node_assess_readiness
    def forced_exit_assess(state):
        state = original_assess(state)
        state["readiness_score"] = 1.0 # Force goal_achieved
        return state
        
    # We patch the node method for this instance test
    agent.node_assess_readiness = forced_exit_assess
    
    # Resume the graph by providing sources
    result = agent.provide_sources(goal_id, new_sources)
    
    # Verification
    assert result["status"] == "assessed"
    assert "pytest_guide.md" in result["processed_files"]
    assert "unittest_docs.pdf" in result["processed_files"]
    assert len(result["sources_collected"]) == 0 # Queue should be cleared


def test_continuous_learning_loop(agent):
    """Test the conditional edge that loops back if readiness is low."""
    goal_id = "test-loop-789"
    
    # 1. Initialize
    agent.start_learning(goal_id, "Complex Topic")
    
    # 2. Provide insufficient sources (score will be low)
    # 2 files / 2 subtopics = 0.5 (need 0.8 to exit)
    result_1 = agent.provide_sources(goal_id, [
        {"filename": "doc1.txt", "content": "A"},
        {"filename": "doc2.txt", "content": "B"}
    ])
    
    # Because readiness is 0.5 < 0.8, it should loop back to recommend -> await
    assert result_1["status"] == "awaiting_sources"
    assert result_1["readiness_score"] == 0.5
    assert len(result_1["processed_files"]) == 2
    
    # 3. Provide more sources to achieve readiness
    # 4 files / 2 subtopics = 1.0 (exits)
    result_2 = agent.provide_sources(goal_id, [
        {"filename": "doc3.txt", "content": "C"},
        {"filename": "doc4.txt", "content": "D"}
    ])
    
    # Node should hit 'goal_achieved' (END)
    assert result_2["status"] == "assessed"
    assert result_2["readiness_score"] == 1.0
    assert len(result_2["processed_files"]) == 4


def test_resume_nonexistent_thread(agent):
    """Test providing sources to an invalid goal id."""
    result = agent.provide_sources("invalid-id", [{"filename": "f.txt", "content": ""}])
    assert result == {} # Returns empty dict on failure


def test_decomposer_error_handling(mock_config, mock_logger):
    """Test graceful handling when the decomposer throws an error."""
    faulty_decomposer = MagicMock()
    faulty_decomposer.decompose.side_effect = Exception("LLM Timeout")
    
    agent = AgentGraph(mock_config, mock_logger, faulty_decomposer)
    result = agent.start_learning("error-goal", "Resilience")
    
    # It should catch the error and fall back to the main topic
    assert result["error"] == "LLM Timeout"
    assert result["sub_topics"] == ["Resilience"] # Fallback single topic
    assert result["status"] == "awaiting_sources" # Still proceeds safely
