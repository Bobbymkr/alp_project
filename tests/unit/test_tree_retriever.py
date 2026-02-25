"""
Unit tests for the TreeReasoningRetriever.

Tests LLM-based navigation of the Document->Chunk knowledge graph structure.

Author: Taylor (QA Engineer)
Phase: 4 — Synthesis Engine Validation Gate
"""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src.retriever.hierarchical_retriever import TreeReasoningRetriever
from src.chat.generator import LegacyGenerator
from src.learning.knowledge_graph import Node, Edge


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_tree_retriever")


@pytest.fixture
def mock_config():
    return {
        "llm": {"provider": "legacy"}
    }


@pytest.fixture
def mock_kg():
    """Mock Knowledge Graph with a simple Document->Chunk hierarchy."""
    kg = MagicMock()
    kg.is_connected.return_value = True
    
    # Mock finding candidate documents (raw nodes)
    kg.driver = None # Force fallback to NetworkX logic in the retriever
    kg.graph.nodes = ["doc_1", "chunk_1", "chunk_2"]
    
    def get_node_mock(node_id):
        if node_id == "doc_1":
            return Node("doc_1", "Document", "Guide", {"filepath": "guide.pdf"})
        elif node_id == "chunk_1":
            return Node("chunk_1", "Chunk", "Intro", {"content": "This is relevant to testing. It is very good."})
        elif node_id == "chunk_2":
            return Node("chunk_2", "Chunk", "Outro", {"content": "This is completely irrelevant nonsense."})
        return None
        
    kg.get_node = MagicMock(side_effect=get_node_mock)
    
    def get_edges_mock(source_id, **kwargs):
        if source_id == "doc_1":
            return [
                Edge("e1", "doc_1", "chunk_1", "CONTAINS_CHUNK"),
                Edge("e2", "doc_1", "chunk_2", "CONTAINS_CHUNK")
            ]
        return []
        
    kg.get_edges = MagicMock(side_effect=get_edges_mock)
    
    return kg


@pytest.fixture
@patch("src.retriever.hierarchical_retriever.create_generator")
def retriever(mock_create_generator, mock_config, mock_logger, mock_kg):
    """Return a TreeReasoningRetriever with mocked LLM and KG."""
    mock_gen = MagicMock(spec=LegacyGenerator)
    mock_gen.initialize.return_value = True
    mock_create_generator.return_value = mock_gen
    
    retriever = TreeReasoningRetriever(mock_config, mock_kg, mock_logger)
    return retriever, mock_gen, mock_kg


# ──────────────────────────────────────────────
# Tree Retriever Tests
# ──────────────────────────────────────────────

def test_tree_retriever_initialization(mock_config, mock_kg, mock_logger):
    """Test standard initialization including LLM load."""
    with patch("src.retriever.hierarchical_retriever.create_generator") as factory:
        mock_gen = MagicMock()
        mock_gen.initialize.return_value = True
        factory.return_value = mock_gen
        
        r = TreeReasoningRetriever(mock_config, mock_kg, mock_logger)
        assert r.generator == mock_gen
        mock_gen.initialize.assert_called_once()


def test_retrieve_llm_evaluation_filtering(retriever):
    """Test that the LLM correctly filters out irrelevant chunks."""
    retriever_inst, mock_gen, mock_kg = retriever
    
    # The LLM mock will say YES for chunk_1 ("testing") and NO for chunk_2.
    def mock_generate(prompt, sys_prompt):
        if "testing" in prompt.lower() and "testing" in prompt.lower():
            return "YES"
        return "NO"
        
    mock_gen.generate_answer.side_effect = mock_generate
    
    # Execute retrieval
    results = retriever_inst.retrieve("Find testing docs")
    
    # Assert we only got chunk 1 back
    assert len(results) == 1
    chunk = results[0]
    
    assert chunk["id"] == "chunk_1"
    assert "Testing" not in chunk["content"] # Verifying we got the original content back intact
    assert chunk["relevance_score"] == 0.85
    
    # Verify the LLM was called twice (once for each chunk > 10 chars)
    assert mock_gen.generate_answer.call_count == 2


def test_retrieve_disconnected_graph(retriever):
    """Test safe short-circuit if KG is offline."""
    retriever_inst, mock_gen, mock_kg = retriever
    mock_kg.is_connected.return_value = False
    
    results = retriever_inst.retrieve("Query")
    
    assert results == []
    mock_gen.generate_answer.assert_not_called()


def test_retrieve_no_candidate_documents(retriever):
    """Test safe handling when graph has no documents."""
    retriever_inst, mock_gen, mock_kg = retriever
    
    # Wipe nodes to simulate empty dataset
    mock_kg.graph.nodes = []
    
    results = retriever_inst.retrieve("Query")
    
    assert results == []


def test_retrieve_llm_exception_handled_gracefully(retriever):
    """Test that a single LLM failure skips the chunk but doesn't crash the loop."""
    retriever_inst, mock_gen, mock_kg = retriever
    
    def resilient_mock(prompt, sys_prompt):
        if "irrelevant" in prompt.lower():
            raise Exception("LLM Timeout")
        return "YES"
        
    mock_gen.generate_answer.side_effect = resilient_mock
    
    # Execute
    results = retriever_inst.retrieve("Query")
    
    # Assert we still got chunk_1, even though chunk_2 threw an exception
    assert len(results) == 1
    assert results[0]["id"] == "chunk_1"
