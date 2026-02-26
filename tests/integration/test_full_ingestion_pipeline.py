"""
Integration test for the Full Ingestion Pipeline.

Validates the end-to-end flow from dropping a document to 
vectorization, knowledge graph population, and initial agent analysis.

Author: Taylor (QA Engineer)
Phase: 8 — Integration Validation Gate
"""

import os
import shutil
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from src.learning.learning_processor import LearningProcessor
from src.retriever.vector_store import VectorStore
from src.learning.knowledge_graph import KnowledgeGraphProvider
from src.learning.fact_extractor import FactExtractor


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def temp_workspace():
    """Create a temporary workspace mimicking the colab/local folders."""
    workspace = tempfile.mkdtemp()
    os.makedirs(os.path.join(workspace, "data", "new_books"), exist_ok=True)
    
    yield workspace
    
    shutil.rmtree(workspace)


@pytest.fixture
def mock_processor(temp_workspace):
    """Setup processor with fast/mocked dependencies to avoid massive LLM calls."""
    mock_vector = MagicMock(spec=VectorStore)
    mock_kg = MagicMock(spec=KnowledgeGraphProvider)
    mock_extractor = MagicMock(spec=FactExtractor)
    mock_logger = MagicMock()
    
    # Simulate LLM extracting two simple facts from any text
    mock_extractor.extract_facts.return_value = [
        {"subject": "AI", "predicate": "impacts", "object": "healthcare", "perspective": "neutral", "confidence": 0.9}
    ]
    
    processor = LearningProcessor(mock_vector, mock_kg, mock_extractor, mock_logger)
    return processor, mock_vector, mock_kg


# ──────────────────────────────────────────────
# Integration Tests
# ──────────────────────────────────────────────

def test_full_ingestion_flow(temp_workspace, mock_processor):
    """Test the journey of a plain text string into graph and vector indexes."""
    processor, mock_vector, mock_kg = mock_processor
    
    test_content = "AI significantly impacts the modern healthcare industry by optimizing diagnostics."
    source_name = "test_doc_v1.txt"
    
    # Run the ingestion orchestrator
    result = processor.process_document(test_content, source_name)
    
    assert result is True
    
    # Did we chunk and vector-store it?
    mock_vector.add_texts.assert_called()
    
    # Did we extract facts?
    processor.fact_extractor.extract_facts.assert_called()
    
    # Did we push to the graph?
    mock_kg.insert_node.assert_any_call("AI", "Concept", {"source": source_name})
    mock_kg.insert_node.assert_any_call("healthcare", "Concept", {"source": source_name})
    mock_kg.insert_edge.assert_called_once()
