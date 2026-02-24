"""
Unit tests for the Document Tree Builder.

Author: Taylor (QA Engineer)
Phase: 2 — Knowledge Graph Validation Gate
"""

import hashlib
import logging
from unittest.mock import MagicMock, call

import pytest

from src.retriever.document_tree_builder import DocumentTreeBuilder
from src.learning.knowledge_graph import Edge, KnowledgeGraphProvider, Node


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_document_tree")


@pytest.fixture
def mock_kg():
    """Mock Knowledge Graph Provider."""
    kg = MagicMock(spec=KnowledgeGraphProvider)
    kg.is_connected.return_value = True
    return kg


@pytest.fixture
def tree_builder(mock_kg, mock_logger):
    return DocumentTreeBuilder(mock_kg, mock_logger)


# ──────────────────────────────────────────────
# Document Tree Builder Tests
# ──────────────────────────────────────────────

def test_build_tree_not_connected(tree_builder, mock_kg):
    """Test behavior when graph is disconnected."""
    mock_kg.is_connected.return_value = False
    
    result = tree_builder.build_tree([{"content": "test"}], "test.txt")
    
    assert result is False
    mock_kg.add_node.assert_not_called()


def test_build_tree_empty_chunks(tree_builder, mock_kg):
    """Test behavior with empty chunks."""
    result = tree_builder.build_tree([], "test.txt")
    
    assert result is True
    mock_kg.add_node.assert_not_called()


def test_build_tree_single_chunk(tree_builder, mock_kg):
    """Test building a tree with a single chunk (no sequence edges)."""
    chunks = [
        {"content": "Chunk 1 text", "metadata": {"page_number": 1}}
    ]
    filename = "test_doc.pdf"
    
    result = tree_builder.build_tree(chunks, filename)
    
    assert result is True
    
    # Verify Nodes Added (1 Document + 1 Chunk)
    assert mock_kg.add_node.call_count == 2
    
    doc_node_call = mock_kg.add_node.call_args_list[0]
    doc_node = doc_node_call[0][0]
    assert doc_node.type == "Document"
    assert doc_node.label == "test_doc.pdf"
    assert doc_node.properties["total_chunks"] == 1
    
    chunk_node_call = mock_kg.add_node.call_args_list[1]
    chunk_node = chunk_node_call[0][0]
    assert chunk_node.type == "Chunk"
    assert chunk_node.label == "Chunk 1"
    assert chunk_node.properties["page_number"] == 1
    assert "Chunk 1 text" in chunk_node.properties["content"]
    
    # Verify Edges Added (1 Contains)
    assert mock_kg.add_edge.call_count == 1
    edge = mock_kg.add_edge.call_args[0][0]
    assert edge.source_id == doc_node.id
    assert edge.target_id == chunk_node.id
    assert edge.relationship == "CONTAINS_CHUNK"


def test_build_tree_multiple_chunks(tree_builder, mock_kg):
    """Test building a tree with multiple chunks (sequence edges)."""
    chunks = [
        {"content": "Chunk 1 text", "metadata": {"page_number": 1}},
        {"content": "Chunk 2 text", "metadata": {"page_number": 2}},
        {"content": "Chunk 3 text", "metadata": {"page_number": 3}}
    ]
    filename = "path/to/test_multi.txt"
    doc_id = hashlib.md5(filename.encode()).hexdigest()[:12]
    
    result = tree_builder.build_tree(chunks, filename)
    
    assert result is True
    
    # 1 Document Node + 3 Chunk Nodes
    assert mock_kg.add_node.call_count == 4
    
    # 3 Contains Edges + 2 Next Edges
    assert mock_kg.add_edge.call_count == 5
    
    edges_added = [call[0][0] for call in mock_kg.add_edge.call_args_list]
    
    contains_edges = [e for e in edges_added if e.relationship == "CONTAINS_CHUNK"]
    assert len(contains_edges) == 3
    
    next_edges = [e for e in edges_added if e.relationship == "NEXT"]
    assert len(next_edges) == 2
    
    # Verify sequence logic
    assert next_edges[0].source_id == f"chunk_{doc_id}_0"
    assert next_edges[0].target_id == f"chunk_{doc_id}_1"
    
    assert next_edges[1].source_id == f"chunk_{doc_id}_1"
    assert next_edges[1].target_id == f"chunk_{doc_id}_2"


def test_build_tree_content_truncation(tree_builder, mock_kg):
    """Test that long chunk contents are truncated in the node properties."""
    long_content = "A" * 500
    chunks = [{"content": long_content, "metadata": {}}]
    
    tree_builder.build_tree(chunks, "doc.txt")
    
    chunk_node = mock_kg.add_node.call_args_list[1][0][0]
    saved_content = chunk_node.properties["content"]
    
    assert len(saved_content) < 500
    assert saved_content.endswith("...")
    assert len(saved_content) == 203 # 200 + '...'
