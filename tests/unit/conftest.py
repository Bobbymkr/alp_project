"""
Shared pytest fixtures for unit tests.

This conftest.py provides fixtures for all unit tests.
"""

import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


@pytest.fixture
def temp_cache_dir():
    """Provide temporary cache directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def temp_domains_dir():
    """Provide temporary domains directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def test_config():
    """Provide test configuration."""
    return {
        "features": {
            "perspectives_enabled": True,
        },
        "perspectives": {
            "enabled": True,
            "extraction_batch_size": 10,
            "confidence_threshold": 0.6,
            "max_retries": 3,
            "retry_delay_seconds": 0.1,
            "cache_enabled": True,
            "confidence": {
                "weight_vector_similarity": 0.25,
                "weight_source_authority": 0.30,
                "weight_extraction_quality": 0.25,
                "weight_perspective_clarity": 0.20,
            },
            "source_authority": {
                "arxiv": 0.90,
                "youtube_verified": 0.75,
                "youtube_general": 0.60,
                "pdf_academic": 0.80,
                "pdf_general": 0.70,
                "web": 0.50,
                "audio": 0.55,
                "video": 0.55,
                "code": 0.65,
            },
            "conflict_detection": {
                "similarity_threshold": 0.85,
                "min_confidence": 0.7,
                "min_chunks_per_cluster": 2,
                "cache_enabled": True,
                "cache_dir": "data/conflict_cache",
            },
            "domains": {
                "domains_dir": "data/domains",
                "auto_fetch_enabled": True,
                "approval_required": True,
            },
        },
        "paths": {
            "perspective_cache_dir": "data/perspective_cache",
        },
    }


@pytest.fixture
def test_logger():
    """Provide test logger."""
    import logging

    logger = logging.getLogger("test_perspective_unit")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(logging.DEBUG)
        logger.addHandler(handler)

    return logger
