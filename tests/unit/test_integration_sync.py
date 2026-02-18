"""
Unit Tests for Perspective Pipeline Integration

Tests the integration module with mocked dependencies.

Run: pytest tests/unit/test_integration_sync.py -v
"""

import os
import sys
import tempfile
from unittest.mock import MagicMock, AsyncMock, patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.integration import (
    PerspectivePipelineIntegration,
    create_perspective_integration,
)
from src.perspective.models import PerspectiveType, StanceType
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
    MockChatEngine,
    MockEmbedder,
)


class TestIntegrationInit:
    """Tests for integration initialization."""

    def test_init_disabled(self):
        """Test initialization when perspectives disabled."""
        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        assert integration.enabled is False

    def test_init_enabled(self):
        """Test initialization when perspectives enabled."""
        config = create_test_config()
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        assert integration.enabled is True

    def test_init_with_chat_engine(self):
        """Test initialization with chat engine."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        integration = PerspectivePipelineIntegration(
            config, logger, chat_engine=mock_chat
        )

        assert integration.chat_engine is not None

    def test_init_with_embedder(self):
        """Test initialization with embedder."""
        config = create_test_config()
        logger = create_test_logger()
        mock_embed = MockEmbedder()

        integration = PerspectivePipelineIntegration(
            config, logger, embedder=mock_embed
        )

        assert integration.embedder is not None

    def test_set_chat_engine_creates_extractor(self):
        """Test that setting chat engine creates extractor."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        integration = PerspectivePipelineIntegration(config, logger)
        integration.set_chat_engine(mock_chat)

        assert integration.extractor is not None

    def test_set_embedder_creates_conflict_detector(self):
        """Test that setting embedder creates conflict detector when chat engine present."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()
        mock_embed = MockEmbedder()

        integration = PerspectivePipelineIntegration(config, logger)
        integration.set_chat_engine(mock_chat)
        integration.set_embedder(mock_embed)

        assert integration.conflict_detector is not None


class TestIntegrationProcessChunks:
    """Tests for chunk processing."""

    @pytest.fixture
    def integration_disabled(self):
        """Create disabled integration."""
        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()
        return PerspectivePipelineIntegration(config, logger)

    @pytest.fixture
    def integration_enabled(self):
        """Create enabled integration."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()
        integration = PerspectivePipelineIntegration(
            config, logger, chat_engine=mock_chat
        )
        integration.set_chat_engine(mock_chat)
        return integration

    def test_process_chunks_disabled_returns_defaults(self, integration_disabled):
        """Test that disabled integration returns default metadata."""
        chunks = [{"text": "test content", "metadata": {}}]

        result = integration_disabled._process_chunks_fallback(
            chunks, "pdf", "test.pdf"
        )

        assert len(result) == 1
        assert result[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    def test_process_chunks_empty_input(self, integration_disabled):
        """Test processing empty chunk list."""
        result = integration_disabled._process_chunks_fallback([], "pdf", "test.pdf")

        assert result == []

    def test_create_default_metadata(self, integration_disabled):
        """Test creating default metadata."""
        chunk = {"text": "test", "metadata": {"existing": "value"}}

        metadata = integration_disabled._create_default_metadata(chunk, "arxiv")

        assert metadata["perspective_type"] == PerspectiveType.UNCLASSIFIED.value
        assert metadata["source_type"] == "arxiv"
        assert metadata["existing"] == "value"

    def test_get_chunk_text_dict(self, integration_disabled):
        """Test extracting text from dict chunk."""
        chunk = {"text": "sample text"}

        text = integration_disabled._get_chunk_text(chunk)

        assert text == "sample text"

    def test_get_chunk_text_page_content(self, integration_disabled):
        """Test extracting text from object with page_content."""
        mock_doc = MagicMock()
        mock_doc.page_content = "page content text"

        text = integration_disabled._get_chunk_text(mock_doc)

        assert text == "page content text"

    def test_get_chunk_text_string(self, integration_disabled):
        """Test extracting text from string."""
        text = integration_disabled._get_chunk_text("plain string")

        assert text == "plain string"

    def test_get_chunk_metadata_dict(self, integration_disabled):
        """Test extracting metadata from dict."""
        chunk = {"metadata": {"key": "value"}}

        metadata = integration_disabled._get_chunk_metadata(chunk)

        assert metadata == {"key": "value"}

    def test_get_chunk_metadata_object(self, integration_disabled):
        """Test extracting metadata from object."""
        mock_doc = MagicMock()
        mock_doc.metadata = {"page": 1}

        metadata = integration_disabled._get_chunk_metadata(mock_doc)

        assert metadata == {"page": 1}

    def test_get_chunk_metadata_none(self, integration_disabled):
        """Test extracting metadata when none present."""
        metadata = integration_disabled._get_chunk_metadata("plain string")

        assert metadata == {}

    def test_generate_chunk_id_deterministic(self, integration_disabled):
        """Test that chunk ID generation is deterministic."""
        id1 = integration_disabled._generate_chunk_id("test.pdf", 0)
        id2 = integration_disabled._generate_chunk_id("test.pdf", 0)

        assert id1 == id2
        assert len(id1) == 16

    def test_generate_chunk_id_different_paths(self, integration_disabled):
        """Test chunk IDs differ for different paths."""
        id1 = integration_disabled._generate_chunk_id("test1.pdf", 0)
        id2 = integration_disabled._generate_chunk_id("test2.pdf", 0)

        assert id1 != id2


class TestIntegrationConfidence:
    """Tests for confidence calculation."""

    @pytest.fixture
    def integration(self):
        """Create integration for confidence tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectivePipelineIntegration(config, logger)

    def test_calculate_confidence_basic(self, integration):
        """Test basic confidence calculation."""
        metadata = {
            "perspective_type": "pro",
            "stance": "supportive",
            "confidence_extraction": 0.8,
            "source_type": "arxiv",
        }

        confidence = integration.calculate_confidence(metadata, vector_similarity=0.7)

        assert 0.0 <= confidence <= 1.0

    def test_calculate_confidence_high_quality(self, integration):
        """Test confidence for high quality source."""
        metadata = {
            "perspective_type": "pro",
            "stance": "supportive",
            "confidence_extraction": 0.95,
            "source_type": "arxiv",
        }

        confidence = integration.calculate_confidence(metadata, vector_similarity=0.9)

        assert confidence > 0.7

    def test_calculate_confidence_low_quality(self, integration):
        """Test confidence for low quality source."""
        metadata = {
            "perspective_type": "neutral",
            "stance": "neutral",
            "confidence_extraction": 0.4,
            "source_type": "web",
        }

        confidence = integration.calculate_confidence(metadata, vector_similarity=0.3)

        assert confidence < 0.7


class TestIntegrationSourceType:
    """Tests for source type detection."""

    @pytest.fixture
    def integration(self):
        """Create integration for source type tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectivePipelineIntegration(config, logger)

    def test_detect_source_type_arxiv(self, integration):
        """Test detecting arxiv source."""
        source_type = integration.get_source_type("https://arxiv.org/abs/2301.12345")

        assert source_type == "arxiv"

    def test_detect_source_type_youtube(self, integration):
        """Test detecting youtube source."""
        source_type = integration.get_source_type("https://youtube.com/watch?v=test")

        assert source_type == "youtube"

    def test_detect_source_type_pdf(self, integration):
        """Test detecting PDF source."""
        source_type = integration.get_source_type("/path/to/document.pdf")

        assert source_type == "pdf"

    def test_detect_source_type_web(self, integration):
        """Test detecting web source."""
        source_type = integration.get_source_type("https://example.com/article")

        assert source_type == "web"


class TestIntegrationFactory:
    """Tests for factory function."""

    def test_factory_creates_integration(self):
        """Test that factory creates integration."""
        config = create_test_config()
        logger = create_test_logger()

        integration = create_perspective_integration(config, logger)

        assert isinstance(integration, PerspectivePipelineIntegration)

    def test_factory_with_dependencies(self):
        """Test factory with chat engine and embedder."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()
        mock_embed = MockEmbedder()

        integration = create_perspective_integration(
            config, logger, chat_engine=mock_chat, embedder=mock_embed
        )

        assert integration.chat_engine is not None
        assert integration.embedder is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
