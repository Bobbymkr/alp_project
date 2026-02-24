"""
Unit tests for the Fact Extractor.

Author: Taylor (QA Engineer)
Phase: 2 — Knowledge Graph Validation Gate
"""

import json
import logging
from unittest.mock import MagicMock

import pytest

from src.learning.fact_extractor import FactExtractor
from src.chat.generator import LegacyGenerator


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_fact_extractor")


@pytest.fixture
def mock_generator():
    """Mock generator that returns a predictable JSON string."""
    generator = MagicMock(spec=LegacyGenerator)
    
    def mock_generate_answer(prompt, system_prompt=None):
        response_data = {
            "nodes": [
                {"id": "python", "label": "Python", "type": "Concept"},
                {"id": "guido_van_rossum", "label": "Guido van Rossum", "type": "Person"}
            ],
            "edges": [
                {"source_id": "guido_van_rossum", "target_id": "python", "relationship": "CREATED"}
            ]
        }
        return json.dumps(response_data)
        
    generator.generate_answer.side_effect = mock_generate_answer
    return generator


@pytest.fixture
def extractor(mock_generator, mock_logger):
    return FactExtractor(mock_generator, mock_logger)


# ──────────────────────────────────────────────
# Fact Extractor Tests
# ──────────────────────────────────────────────

def test_extract_facts_valid_input(extractor, mock_generator):
    """Test successful extraction from valid text."""
    text = "Python was created by Guido van Rossum."
    metadata = {"source_file": "history.txt"}
    
    result = extractor.extract_facts(text, metadata)
    
    assert "nodes" in result
    assert "edges" in result
    
    nodes = result["nodes"]
    assert len(nodes) == 2
    
    # Assert nodes are valid dataclasses
    assert nodes[0].id == "python"
    assert nodes[0].type == "Concept"
    assert nodes[0].properties["extracted_from"] == "history.txt"
    
    assert nodes[1].id == "guido_van_rossum"
    assert nodes[1].type == "Person"
    
    edges = result["edges"]
    assert len(edges) == 1
    
    # Assert edges are valid dataclasses
    assert edges[0].source_id == "guido_van_rossum"
    assert edges[0].target_id == "python"
    assert edges[0].relationship == "CREATED"
    assert edges[0].properties["source_metadata"]["source_file"] == "history.txt"
    
    # Verify the generator was called
    mock_generator.generate_answer.assert_called_once()
    call_args = mock_generator.generate_answer.call_args[1]
    assert text in call_args["prompt"]
    assert "CRITICAL RULES" in call_args["system_prompt"]


def test_extract_facts_empty_input(extractor, mock_generator):
    """Test extraction with empty or too short text."""
    result = extractor.extract_facts("Too short")
    
    assert len(result["nodes"]) == 0
    assert len(result["edges"]) == 0
    mock_generator.generate_answer.assert_not_called()


def test_json_parsing_markdown(extractor):
    """Test parsing LLM response wrapped in markdown block."""
    markdown_response = '''Here are the facts:
```json
{
  "nodes": [{"id": "test", "label": "Test", "type": "Concept"}],
  "edges": []
}
```
Hope this helps!'''
    
    parsed = extractor._parse_json_response(markdown_response)
    
    assert len(parsed["nodes"]) == 1
    assert parsed["nodes"][0]["id"] == "test"


def test_json_parsing_embedded(extractor):
    """Test parsing JSON embedded deep in conversational text."""
    embedded_response = '''
    I analyzed the text and found the following facts.
    {
      "nodes": [{"id": "embedded", "label": "Embedded", "type": "Concept"}],
      "edges": []
    }
    All facts have been extracted according to strict rules.
    '''
    
    parsed = extractor._parse_json_response(embedded_response)
    
    assert len(parsed["nodes"]) == 1
    assert parsed["nodes"][0]["id"] == "embedded"


def test_json_parsing_invalid(extractor, mock_logger):
    """Test handling of completely invalid JSON."""
    invalid_response = "I couldn't find any facts."
    
    parsed = extractor._parse_json_response(invalid_response)
    
    assert len(parsed["nodes"]) == 0
    assert len(parsed["edges"]) == 0


def test_fact_id_sanitization(extractor, mock_generator):
    """Test that IDs and relationships are correctly sanitized."""
    def mock_dirty_response(prompt, system_prompt=None):
        return json.dumps({
            "nodes": [{"id": "Dirty ID!@#", "label": "Dirty ID!@#", "type": "Concept"}],
            "edges": [{"source_id": "Dirty ID!@#", "target_id": "test", "relationship": "bad-relation!"}]
        })
        
    mock_generator.generate_answer.side_effect = mock_dirty_response
    
    result = extractor.extract_facts("Some text.")
    
    nodes = result["nodes"]
    assert len(nodes) == 1
    assert nodes[0].id == "dirty_id___"
    assert nodes[0].label == "Dirty ID!@#"
    
    edges = result["edges"]
    assert len(edges) == 1
    assert edges[0].source_id == "dirty_id___"
    assert edges[0].relationship == "BAD_RELATION_"
