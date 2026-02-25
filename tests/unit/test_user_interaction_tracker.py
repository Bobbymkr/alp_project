"""
Unit tests for the User Interaction Tracker.

Validates SQLite-backed recording of queries and topic heatmapping.

Author: Taylor (QA Engineer)
Phase: 7 — User Interaction Validation Gate
"""

import logging
import os
import sqlite3
from unittest.mock import MagicMock

import pytest

from src.learning.user_interaction_tracker import UserInteractionTracker


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_logger():
    return logging.getLogger("test_user_interaction")


@pytest.fixture
def temp_db_config(tmp_path):
    """Provides a temporary, throw-away SQLite DB per test."""
    db_dir = tmp_path / "data"
    db_dir.mkdir()
    return {"database": {"persist_directory": str(db_dir)}}


@pytest.fixture
def tracker(temp_db_config, mock_logger):
    """Instantiate a fresh tracker connected to the temporary DB."""
    return UserInteractionTracker(temp_db_config, mock_logger)


# ──────────────────────────────────────────────
# User Interaction Tracker Tests
# ──────────────────────────────────────────────

def test_record_query_and_topic_frequency(tracker):
    """Test that queries are recorded and grouped by topic properly."""
    # Simulate a user asking 5 questions about "Python"
    for _ in range(5):
        tracker.record_query("How do I write Python?", topic="Python")
        
    # Simulate a user asking 2 questions about "Docker"
    for _ in range(2):
        tracker.record_query("What is Docker?", topic="Docker")
        
    freqs = tracker.get_topic_frequency()
    
    assert len(freqs) == 2
    assert freqs[0]["topic"] == "Python"
    assert freqs[0]["count"] == 5
    
    assert freqs[1]["topic"] == "Docker"
    assert freqs[1]["count"] == 2


def test_get_priority_topics(tracker):
    """Test that topics only hit 'priority' status when threshold met."""
    tracker.record_query("Q1", topic="HighPriority")
    tracker.record_query("Q2", topic="HighPriority")
    tracker.record_query("Q3", topic="HighPriority")
    
    tracker.record_query("Q1", topic="LowPriority")
    
    priorities = tracker.get_priority_topics()
    
    # Priority requires >= 3 queries
    assert len(priorities) == 1
    assert priorities[0] == "HighPriority"


def test_topic_heuristic_fallback(tracker):
    """Test that the primitive fallback logic pulls *something* if no topic is given."""
    tracker.record_query("Can you tell me about authentication?")
    
    freqs = tracker.get_topic_frequency()
    
    assert len(freqs) == 1
    # Fallback currently grabs the last substantial word
    assert freqs[0]["topic"] == "authentication"
