"""
Unit tests for the Correction Handler.

Validates the mechanisms for flagging facts as incorrect and 
triggering topological cascades to doubt downstream inferences.

Author: Taylor (QA Engineer)
Phase: 7 — User Interaction Validation Gate
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.learning.correction_handler import CorrectionHandler
from src.learning.knowledge_graph import KnowledgeGraphProvider


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_correction_handler")


@pytest.fixture
def mock_kg():
    kg = MagicMock(spec=KnowledgeGraphProvider)
    kg.is_connected.return_value = True
    return kg


@pytest.fixture
def handler(mock_kg, mock_logger):
    return CorrectionHandler(mock_kg, mock_logger)


# ──────────────────────────────────────────────
# Correction Handler Tests
# ──────────────────────────────────────────────

def test_mark_fact_incorrect_success(handler):
    """Test standard soft-delete flow including cascade."""
    # We mock out the deep simulated logic to just verify control flow
    handler._simulate_soft_delete = MagicMock(return_value=True)
    handler.propagate_correction = MagicMock()
    
    result = handler.mark_fact_incorrect("fact_123", "Outdated statistic")
    
    assert result is True
    handler._simulate_soft_delete.assert_called_once_with("fact_123", "Outdated statistic")
    
    # Cascade MUST fire if the delete was successful
    handler.propagate_correction.assert_called_once_with("fact_123")


def test_mark_fact_incorrect_failure_no_cascade(handler):
    """Test that failed deletions don't trigger phantom cascades."""
    handler._simulate_soft_delete = MagicMock(return_value=False)
    handler.propagate_correction = MagicMock()
    
    result = handler.mark_fact_incorrect("fact_123", "Outdated statistic")
    
    assert result is False
    handler.propagate_correction.assert_not_called()


def test_mark_fact_incorrect_disconnected_graph(handler, mock_kg):
    """Test graceful handling when DB is down."""
    mock_kg.is_connected.return_value = False
    
    handler._simulate_soft_delete = MagicMock()
    
    result = handler.mark_fact_incorrect("fact_123", "Doesn't matter")
    
    assert result is False
    handler._simulate_soft_delete.assert_not_called()


def test_confirm_inference(handler):
    """Test the positive feedback loop."""
    result = handler.confirm_inference("inf_999")
    assert result is True
