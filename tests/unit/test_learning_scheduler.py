"""
Unit tests for the Learning Scheduler.

Tests the watchdog event hooking and file deduplication logic
to prevent re-ingesting identical PDFs.

Author: Taylor (QA Engineer)
Phase: 7 — User Interaction Validation Gate
"""

import logging
import os
import time
from unittest.mock import MagicMock, patch

import pytest

from src.learning.learning_scheduler import LearningScheduler, DocumentDropHandler


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_learning_scheduler")


@pytest.fixture
def temp_watch_config(tmp_path):
    """Provides a temporary, throw-away directory to watch."""
    watch_dir = tmp_path / "new_books"
    watch_dir.mkdir()
    return {"scheduler": {"watch_dir": str(watch_dir)}}


@pytest.fixture
def scheduler(temp_watch_config, mock_logger):
    """Instantiate a fresh scheduler hooked to the temp directory."""
    sch = LearningScheduler(temp_watch_config, mock_logger)
    return sch


# ──────────────────────────────────────────────
# Learning Scheduler Tests
# ──────────────────────────────────────────────

def test_document_drop_handler_filters_extensions(scheduler):
    """Test that the watchdog event handler only accepts specific extensions."""
    handler = DocumentDropHandler(scheduler)
    scheduler.queue_document = MagicMock()
    
    # Simulate valid PDF
    mock_event_pdf = MagicMock()
    mock_event_pdf.is_directory = False
    mock_event_pdf.src_path = "test_file.pdf"
    
    handler.on_created(mock_event_pdf)
    scheduler.queue_document.assert_called_once_with("test_file.pdf")
    
    # Simulate invalid image
    scheduler.queue_document.reset_mock()
    mock_event_jpg = MagicMock()
    mock_event_jpg.is_directory = False
    mock_event_jpg.src_path = "vacation_photo.jpg"
    
    handler.on_created(mock_event_jpg)
    scheduler.queue_document.assert_not_called()
    
    # Simulate directory creation
    mock_event_dir = MagicMock()
    mock_event_dir.is_directory = True
    mock_event_dir.src_path = "Subfolder/"
    
    handler.on_created(mock_event_dir)
    scheduler.queue_document.assert_not_called()


@patch("src.learning.learning_scheduler.time.sleep")
def test_queue_document_deduplication(mock_sleep, scheduler, tmp_path):
    """Test that existing duplicates are skipped and new docs trigger the agent."""
    scheduler._trigger_agent_loop = MagicMock()
    
    # Create an actual empty file to pass the os.path.exists check
    # But wait, it also checks for size == 0, so we must write a bite.
    test_file = tmp_path / "valid_doc.txt"
    with open(test_file, "w") as f:
        f.write("Some content")
        
    filepath = str(test_file)
    
    # 1. Test Duplicate Case
    scheduler._check_duplicate = MagicMock(return_value=True)
    
    scheduler.queue_document(filepath)
    
    scheduler._check_duplicate.assert_called_once_with(filepath)
    scheduler._trigger_agent_loop.assert_not_called()
    
    # 2. Test New Unique Case
    scheduler._check_duplicate.reset_mock()
    scheduler._trigger_agent_loop.reset_mock()
    scheduler._check_duplicate.return_value = False
    
    scheduler.queue_document(filepath)
    
    scheduler._trigger_agent_loop.assert_called_once_with(filepath)


@patch("src.learning.learning_scheduler.time.sleep")
def test_queue_document_empty_file(mock_sleep, scheduler, tmp_path):
    """Test that 0-byte corrupt transfers are ignored."""
    scheduler._trigger_agent_loop = MagicMock()
    
    test_file = tmp_path / "empty_doc.pdf"
    open(test_file, "w").close() # Create 0-byte file
        
    filepath = str(test_file)
    
    scheduler.queue_document(filepath)
    
    # Should exit early without even hashing
    scheduler._trigger_agent_loop.assert_not_called()
