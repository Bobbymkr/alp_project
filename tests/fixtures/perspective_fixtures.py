"""
Shared Fixtures for Multi-Perspective Tests

Provides mock objects, test data, and configuration for all perspective tests.
"""

import asyncio
import json
import os
import tempfile
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock
import pytest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.models import (
    ConflictCluster,
    DomainConfig,
    DomainSource,
    DomainStatus,
    ExtractionResult,
    PerspectiveMetadata,
    PerspectiveType,
    SourceStatus,
    StanceType,
)

FIXED_EMBEDDINGS = {
    "pro_1": [0.9, 0.1, 0.0, 0.0, 0.0] * 76,
    "pro_2": [0.85, 0.15, 0.0, 0.0, 0.0] * 76,
    "con_1": [0.1, 0.9, 0.0, 0.0, 0.0] * 76,
    "con_2": [0.15, 0.85, 0.0, 0.0, 0.0] * 76,
    "neutral_1": [0.5, 0.5, 0.5, 0.5, 0.5] * 76,
    "neutral_2": [0.55, 0.55, 0.45, 0.45, 0.5] * 76,
    "orthogonal": [1.0, 0.0, 0.0, 0.0, 0.0] * 76,
    "opposite": [-0.9, -0.1, 0.0, 0.0, 0.0] * 76,
    "zero": [0.0] * 384,
}

MOCK_LLM_RESPONSES = {
    "pro_valid": json.dumps(
        {
            "perspective": "pro",
            "stance": "supportive",
            "confidence": 0.92,
            "topics": ["investing", "index funds"],
            "claims": ["low cost", "diversification"],
        }
    ),
    "con_valid": json.dumps(
        {
            "perspective": "con",
            "stance": "critical",
            "confidence": 0.87,
            "topics": ["investing", "risks"],
            "claims": ["volatility", "lack of control"],
        }
    ),
    "neutral_valid": json.dumps(
        {
            "perspective": "neutral",
            "stance": "neutral",
            "confidence": 0.95,
            "topics": ["finance"],
            "claims": ["factual statement"],
        }
    ),
    "contradict": json.dumps(
        {
            "result": "CONTRADICT",
            "confidence": 0.85,
            "reason": "Statements make opposite claims",
        }
    ),
    "different_viewpoint": json.dumps(
        {
            "result": "DIFFERENT_VIEWPOINT",
            "confidence": 0.75,
            "reason": "Different aspects of same topic",
        }
    ),
    "malformed": "This is not valid JSON at all",
    "partial_json": '{"perspective": "pro", "confidence":',
}

SAMPLE_CHUNKS = [
    {
        "chunk_id": "chunk_001",
        "text": "Index funds provide excellent diversification at low cost.",
        "perspective_type": "pro",
        "embedding": FIXED_EMBEDDINGS["pro_1"],
    },
    {
        "chunk_id": "chunk_002",
        "text": "Index funds lack flexibility and tracking error risk.",
        "perspective_type": "con",
        "embedding": FIXED_EMBEDDINGS["con_1"],
    },
    {
        "chunk_id": "chunk_003",
        "text": "The S&P 500 was created in 1957.",
        "perspective_type": "neutral",
        "embedding": FIXED_EMBEDDINGS["neutral_1"],
    },
]


def create_test_config() -> Dict[str, Any]:
    """Create standard test configuration."""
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


def create_test_logger(name: str = "test_perspective"):
    """Create a test logger."""
    import logging

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(logging.DEBUG)
        logger.addHandler(handler)

    return logger


class MockEmbedder:
    """Mock embedder with configurable responses."""

    def __init__(self, embeddings: Optional[Dict[str, List[float]]] = None):
        self.embeddings = embeddings or FIXED_EMBEDDINGS
        self.call_count = 0
        self.last_texts = []

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts."""
        self.call_count += 1
        self.last_texts = texts

        results = []
        for text in texts:
            if "pro" in text.lower():
                results.append(self.embeddings["pro_1"])
            elif "con" in text.lower() or "risk" in text.lower():
                results.append(self.embeddings["con_1"])
            elif "1957" in text or "neutral" in text.lower():
                results.append(self.embeddings["neutral_1"])
            else:
                results.append(self.embeddings["orthogonal"])

        return results

    def embed(self, text: str) -> List[float]:
        """Embed single text."""
        return self.generate_embeddings([text])[0]


class MockChatEngine:
    """Mock ChatEngine with configurable responses."""

    def __init__(self, responses: Optional[Dict[str, str]] = None):
        self.responses = responses or MOCK_LLM_RESPONSES
        self.call_count = 0
        self.last_prompt = ""
        self._response_sequence = []
        self._sequence_index = 0

    def generate_answer(self, prompt: str) -> str:
        """Generate answer for prompt."""
        self.call_count += 1
        self.last_prompt = prompt

        if self._response_sequence:
            response = self._response_sequence[
                self._sequence_index % len(self._response_sequence)
            ]
            self._sequence_index += 1
            return response

        if "pro" in prompt.lower() and "con" not in prompt.lower():
            return self.responses["pro_valid"]
        elif "con" in prompt.lower():
            return self.responses["con_valid"]
        elif "contradict" in prompt.lower():
            return self.responses["contradict"]
        elif "different" in prompt.lower():
            return self.responses["different_viewpoint"]
        else:
            return self.responses["neutral_valid"]

    async def generate_answer_async(self, prompt: str) -> str:
        """Async generate answer."""
        return self.generate_answer(prompt)

    def set_response_sequence(self, responses: List[str]):
        """Set sequence of responses for multiple calls."""
        self._response_sequence = responses
        self._sequence_index = 0

    def ask(self, question: str, **kwargs) -> Dict[str, Any]:
        """Ask question and return response dict."""
        answer = self.generate_answer(question)
        return {"answer": answer, "sources": [], "metadata": {}}


@pytest.fixture
def test_config():
    """Provide test configuration."""
    return create_test_config()


@pytest.fixture
def test_logger():
    """Provide test logger."""
    return create_test_logger()


@pytest.fixture
def mock_embedder():
    """Provide mock embedder."""
    return MockEmbedder()


@pytest.fixture
def mock_chat_engine():
    """Provide mock chat engine."""
    return MockChatEngine()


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
def sample_chunks():
    """Provide sample chunks for testing."""
    return SAMPLE_CHUNKS.copy()


@pytest.fixture
def sample_extraction_result():
    """Provide sample extraction result."""
    return ExtractionResult(
        chunk_id="test_chunk",
        perspective_type=PerspectiveType.PRO.value,
        stance=StanceType.SUPPORTIVE.value,
        confidence=0.85,
        topics=["test_topic"],
        key_claims=["claim 1", "claim 2"],
    )


@pytest.fixture
def sample_conflict_cluster():
    """Provide sample conflict cluster."""
    return ConflictCluster(
        cluster_id="conflict_001",
        topic="Test conflict",
        domain="test",
        pro_chunks=["chunk_1", "chunk_2"],
        con_chunks=["chunk_3"],
        pro_strength=0.80,
        con_strength=0.75,
        consensus_score=0.35,
    )


@pytest.fixture
def sample_domain_config():
    """Provide sample domain configuration."""
    return DomainConfig.create_new(
        "test_domain", "Test Domain", "A test domain for testing"
    )


@pytest.fixture
def sample_domain_source():
    """Provide sample domain source."""
    return DomainSource(
        source_id="src_001",
        source_type="arxiv",
        url_or_path="https://arxiv.org/abs/2301.12345",
        title="Test Paper",
        author_or_channel="Test Author",
    )


@pytest.fixture
def sample_perspective_metadata():
    """Provide sample perspective metadata."""
    return PerspectiveMetadata(
        perspective_type=PerspectiveType.PRO.value,
        stance=StanceType.SUPPORTIVE.value,
        confidence_extraction=0.88,
        domain_tags=["finance", "investing"],
        topics=["index funds"],
        chunk_id="meta_001",
        source_type="arxiv",
    )
