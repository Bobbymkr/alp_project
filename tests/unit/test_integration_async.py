"""
Async Unit Tests for Perspective Pipeline Integration

Tests async paths with proper mocking.

Run: pytest tests/unit/test_integration_async.py -v
"""

import asyncio
import os
import sys
from unittest.mock import MagicMock, AsyncMock, patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.integration import PerspectivePipelineIntegration
from src.perspective.models import PerspectiveType, StanceType, ExtractionResult
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
    MockChatEngine,
    MockEmbedder,
)


class TestIntegrationProcessChunksAsync:
    """Tests for async chunk processing."""

    @pytest.fixture
    def integration_with_extractor(self):
        """Create integration with mocked extractor."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        integration = PerspectivePipelineIntegration(
            config, logger, chat_engine=mock_chat
        )
        integration.set_chat_engine(mock_chat)

        mock_extractor = MagicMock()
        mock_extractor.extract_batch = AsyncMock(
            return_value=[
                ExtractionResult(
                    chunk_id="chunk_0",
                    perspective_type=PerspectiveType.PRO.value,
                    stance=StanceType.SUPPORTIVE.value,
                    confidence=0.85,
                    topics=["test"],
                ),
                ExtractionResult(
                    chunk_id="chunk_1",
                    perspective_type=PerspectiveType.CON.value,
                    stance=StanceType.CRITICAL.value,
                    confidence=0.75,
                    topics=["test"],
                ),
            ]
        )
        integration.extractor = mock_extractor

        return integration

    @pytest.mark.asyncio
    async def test_process_chunks_with_extractor_success(
        self, integration_with_extractor
    ):
        """Test async process_chunks with mocked extractor."""
        chunks = [
            {"text": "Pro statement about topic", "metadata": {}},
            {"text": "Con statement about topic", "metadata": {}},
        ]

        results = await integration_with_extractor.process_chunks(
            chunks, "arxiv", "test.pdf", domain="test"
        )

        assert len(results) == 2
        assert results[0]["perspective_type"] == PerspectiveType.PRO.value
        assert results[1]["perspective_type"] == PerspectiveType.CON.value

    @pytest.mark.asyncio
    async def test_process_chunks_extractor_returns_default_on_disabled(self):
        """Test that disabled integration returns defaults."""
        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        chunks = [{"text": "test", "metadata": {}}]

        results = await integration.process_chunks(chunks, "pdf", "test.pdf")

        assert len(results) == 1
        assert results[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    @pytest.mark.asyncio
    async def test_process_chunks_no_extractor_returns_default(self):
        """Test that missing extractor returns defaults."""
        config = create_test_config()
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)
        integration.enabled = True
        integration.extractor = None

        chunks = [{"text": "test", "metadata": {}}]

        results = await integration.process_chunks(chunks, "pdf", "test.pdf")

        assert len(results) == 1
        assert results[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    @pytest.mark.asyncio
    async def test_process_chunks_extractor_exception_fallback(self):
        """Test fallback when extractor raises exception."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        integration = PerspectivePipelineIntegration(
            config, logger, chat_engine=mock_chat
        )
        integration.enabled = True

        mock_extractor = MagicMock()
        mock_extractor.extract_batch = AsyncMock(
            side_effect=Exception("Extractor failed")
        )
        integration.extractor = mock_extractor

        chunks = [{"text": "test", "metadata": {}}]

        results = await integration.process_chunks(chunks, "pdf", "test.pdf")

        assert len(results) == 1
        assert results[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value


class TestIntegrationSyncProcessChunks:
    """Tests for synchronous process_chunks_sync."""

    @pytest.fixture
    def integration_disabled(self):
        """Create disabled integration."""
        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()
        return PerspectivePipelineIntegration(config, logger)

    def test_process_chunks_sync_returns_results(self, integration_disabled):
        """Test sync wrapper returns results."""
        chunks = [{"text": "test", "metadata": {}}]

        results = integration_disabled.process_chunks_sync(chunks, "pdf", "test.pdf")

        assert len(results) == 1
        assert results[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    def test_process_chunks_sync_empty_chunks(self, integration_disabled):
        """Test sync wrapper with empty chunks."""
        results = integration_disabled.process_chunks_sync([], "pdf", "test.pdf")

        assert results == []


class TestIntegrationConflictDetectorSetup:
    """Tests for conflict detector initialization."""

    def test_set_embedder_without_chat_no_detector(self):
        """Test that setting embedder without chat doesn't create detector."""
        config = create_test_config()
        logger = create_test_logger()
        mock_embed = MockEmbedder()

        integration = PerspectivePipelineIntegration(config, logger)
        integration.set_embedder(mock_embed)

        assert integration.conflict_detector is None

    def test_set_embedder_with_chat_creates_detector(self):
        """Test that setting embedder with chat creates detector."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()
        mock_embed = MockEmbedder()

        integration = PerspectivePipelineIntegration(config, logger)
        integration.set_chat_engine(mock_chat)
        integration.set_embedder(mock_embed)

        assert integration.conflict_detector is not None


class TestIntegrationEventLoopEdgeCases:
    """Tests for event loop edge cases in sync wrapper."""

    def test_process_chunks_sync_no_event_loop(self):
        """Test sync wrapper when no event loop exists."""
        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        chunks = [{"text": "test", "metadata": {}}]

        import asyncio

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop is None:
            results = integration.process_chunks_sync(chunks, "pdf", "test.pdf")

            assert len(results) == 1

    def test_process_chunks_sync_running_loop_fallback(self):
        """Test sync wrapper uses fallback when loop is running."""
        import asyncio

        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        chunks = [{"text": "test", "metadata": {}}]

        async def run_in_running_loop():
            loop = asyncio.get_running_loop()
            results = integration.process_chunks_sync(chunks, "pdf", "test.pdf")
            return results

        results = asyncio.run(run_in_running_loop())

        assert len(results) == 1
        assert results[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    def test_process_chunks_sync_creates_new_loop(self):
        """Test sync wrapper creates new loop when RuntimeError raised."""
        import asyncio
        from unittest.mock import patch

        config = create_test_config()
        config["features"]["perspectives_enabled"] = False
        logger = create_test_logger()

        integration = PerspectivePipelineIntegration(config, logger)

        chunks = [{"text": "test", "metadata": {}}]

        original_get_loop = asyncio.get_event_loop

        call_count = [0]

        def mock_get_event_loop():
            call_count[0] += 1
            if call_count[0] == 1:
                raise RuntimeError("No running event loop")
            return original_get_loop()

        with patch.object(asyncio, "get_event_loop", side_effect=mock_get_event_loop):
            results = integration.process_chunks_sync(chunks, "pdf", "test.pdf")

            assert len(results) == 1


class TestIntegrationFactory:
    """Tests for factory function."""

    def test_factory_creates_integration(self):
        """Test that factory creates integration."""
        from src.perspective.integration import create_perspective_integration

        config = create_test_config()
        logger = create_test_logger()

        integration = create_perspective_integration(config, logger)

        assert isinstance(integration, PerspectivePipelineIntegration)

    def test_factory_with_dependencies(self):
        """Test factory with chat engine and embedder."""
        from src.perspective.integration import create_perspective_integration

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
