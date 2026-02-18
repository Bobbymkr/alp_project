"""
Async Unit Tests for Perspective Extractor

Tests async extraction paths with proper mocking.

Run: pytest tests/unit/test_extractor_async.py -v
"""

import asyncio
import os
import sys
import tempfile
from unittest.mock import MagicMock, AsyncMock, patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.extractor import PerspectiveExtractor, ExtractionCache
from src.perspective.models import ExtractionResult, PerspectiveType, StanceType
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
    MockChatEngine,
    MOCK_LLM_RESPONSES,
)


class TestExtractionCacheAsync:
    """Tests for ExtractionCache with async context."""

    @pytest.fixture
    def cache_enabled(self):
        """Create enabled cache."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield ExtractionCache(cache_dir=tmpdir, enabled=True)

    @pytest.fixture
    def cache_disabled(self):
        """Create disabled cache."""
        return ExtractionCache(cache_dir="/tmp/cache", enabled=False)

    def test_cache_get_disabled_returns_none(self, cache_disabled):
        """Test that disabled cache returns None."""
        result = cache_disabled.get("any text")
        assert result is None

    def test_cache_set_disabled_no_op(self, cache_disabled):
        """Test that setting on disabled cache does nothing."""
        result = ExtractionResult(
            chunk_id="test",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.8,
        )
        cache_disabled.set("text", result)

    def test_cache_roundtrip(self, cache_enabled):
        """Test cache set and get roundtrip."""
        result = ExtractionResult(
            chunk_id="test_id",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.85,
            topics=["finance"],
            key_claims=["claim1"],
        )

        cache_enabled.set("test text", result)
        retrieved = cache_enabled.get("test text")

        assert retrieved is not None
        assert retrieved.chunk_id == "test_id"
        assert retrieved.perspective_type == PerspectiveType.PRO.value
        assert retrieved.confidence == 0.85

    def test_cache_get_nonexistent(self, cache_enabled):
        """Test getting nonexistent cache entry."""
        result = cache_enabled.get("nonexistent text")
        assert result is None


class TestPerspectiveExtractorAsync:
    """Tests for async extraction methods."""

    @pytest.fixture
    def extractor_with_mock(self):
        """Create extractor with async mock."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=MOCK_LLM_RESPONSES["pro_valid"]
        )
        mock_chat.generate_answer = MagicMock(
            return_value=MOCK_LLM_RESPONSES["pro_valid"]
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_extract_single_success(self, extractor_with_mock):
        """Test successful single extraction."""
        result = await extractor_with_mock.extract_single(
            text="Index funds are great for diversification.",
            chunk_id="test_chunk",
            source_type="arxiv",
        )

        assert result.perspective_type == PerspectiveType.PRO.value
        assert result.confidence > 0

    @pytest.mark.asyncio
    async def test_extract_single_with_domain_context(self, extractor_with_mock):
        """Test extraction with domain context."""
        result = await extractor_with_mock.extract_single(
            text="Some financial advice.",
            chunk_id="test_chunk",
            domain_context="finance",
            source_type="pdf",
        )

        assert result is not None

    @pytest.mark.asyncio
    async def test_extract_batch_success(self, extractor_with_mock):
        """Test successful batch extraction."""
        chunks = [
            {"text": "First chunk about investing.", "chunk_id": "c1"},
            {"text": "Second chunk about risks.", "chunk_id": "c2"},
        ]

        results = await extractor_with_mock.extract_batch(
            chunks, domain_context="finance"
        )

        assert len(results) == 2
        assert all(isinstance(r, ExtractionResult) for r in results)

    @pytest.mark.asyncio
    async def test_extract_batch_empty(self, extractor_with_mock):
        """Test batch extraction with empty list."""
        results = await extractor_with_mock.extract_batch([])

        assert results == []


class TestPerspectiveExtractorGenerateResponse:
    """Tests for _generate_response method."""

    @pytest.fixture
    def extractor_with_async_chat(self):
        """Create extractor with async chat engine."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value='{"perspective": "pro", "confidence": 0.8}'
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.fixture
    def extractor_with_sync_chat(self):
        """Create extractor with sync-only chat engine."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer = MagicMock(
            return_value='{"perspective": "con", "confidence": 0.7}'
        )
        mock_chat.generate_answer_async = AsyncMock(
            return_value='{"perspective": "con", "confidence": 0.7}'
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_generate_response_async(self, extractor_with_async_chat):
        """Test response generation with async method."""
        response = await extractor_with_async_chat._generate_response("test prompt")

        assert "pro" in response

    @pytest.mark.asyncio
    async def test_generate_response_sync_fallback(self, extractor_with_sync_chat):
        """Test response generation with async method available."""
        response = await extractor_with_sync_chat._generate_response("test prompt")

        assert "con" in response


class TestPerspectiveExtractorRetry:
    """Tests for retry logic in extraction."""

    @pytest.fixture
    def extractor_with_failing_then_success_chat(self):
        """Create extractor that fails first, then succeeds."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        config["perspectives"]["max_retries"] = 3
        config["perspectives"]["retry_delay_seconds"] = 0.01
        logger = create_test_logger()

        mock_chat = MagicMock()
        call_count = [0]

        def side_effect(prompt):
            call_count[0] += 1
            if call_count[0] < 3:
                raise Exception("Temporary failure")
            return '{"perspective": "pro", "confidence": 0.8}'

        mock_chat.generate_answer = MagicMock(side_effect=side_effect)
        mock_chat.generate_answer_async = AsyncMock(side_effect=side_effect)

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_extract_single_retries_on_failure(
        self, extractor_with_failing_then_success_chat
    ):
        """Test that extraction retries on failure."""
        result = await extractor_with_failing_then_success_chat.extract_single(
            text="Test text",
            chunk_id="test",
            source_type="arxiv",
        )

        assert result.perspective_type == PerspectiveType.PRO.value


class TestPerspectiveExtractorAllFail:
    """Tests for all retries failing."""

    @pytest.fixture
    def extractor_always_fails(self):
        """Create extractor that always fails."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        config["perspectives"]["max_retries"] = 2
        config["perspectives"]["retry_delay_seconds"] = 0.01
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer = MagicMock(side_effect=Exception("Always fails"))
        mock_chat.generate_answer_async = AsyncMock(
            side_effect=Exception("Always fails")
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_extract_single_all_retries_fail_returns_unclassified(
        self, extractor_always_fails
    ):
        """Test that all retries failing returns unclassified."""
        result = await extractor_always_fails.extract_single(
            text="Test text",
            chunk_id="test",
            source_type="arxiv",
        )

        assert result.perspective_type == PerspectiveType.UNCLASSIFIED.value
        assert result.confidence == 0.0

    @pytest.mark.asyncio
    async def test_extract_batch_all_retries_fail(self, extractor_always_fails):
        """Test batch extraction when all retries fail."""
        chunks = [
            {"text": "First chunk", "chunk_id": "c1"},
            {"text": "Second chunk", "chunk_id": "c2"},
        ]

        results = await extractor_always_fails.extract_batch(chunks)

        assert len(results) == 2
        assert all(
            r.perspective_type == PerspectiveType.UNCLASSIFIED.value for r in results
        )


class TestPerspectiveExtractorCached:
    """Tests for cached extraction paths."""

    @pytest.fixture
    def extractor_with_cache(self):
        """Create extractor with cache enabled."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = True
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value='{"perspective": "pro", "confidence": 0.8}'
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_extract_single_returns_cached(self, extractor_with_cache):
        """Test that cached result is returned from cache."""
        text = "Unique test text for caching"

        result1 = await extractor_with_cache.extract_single(
            text=text,
            chunk_id="first_call",
            source_type="arxiv",
        )

        result2 = await extractor_with_cache.extract_single(
            text=text,
            chunk_id="second_call",
            source_type="arxiv",
        )

        assert result1.perspective_type == result2.perspective_type
        assert result2.chunk_id == "second_call"


class TestPerspectiveExtractorLlmPipeline:
    """Tests for LLM pipeline fallback."""

    @pytest.fixture
    def extractor_with_llm_pipeline(self):
        """Create extractor with llm_pipeline instead of generate_answer."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        del mock_chat.generate_answer_async
        del mock_chat.generate_answer

        mock_tokenizer = MagicMock()
        mock_tokenizer.eos_token_id = 0

        mock_chat.llm_pipeline = MagicMock(
            return_value=[
                {
                    "generated_text": 'Prompt text {"perspective": "pro", "confidence": 0.8}'
                }
            ]
        )
        mock_chat.tokenizer = mock_tokenizer

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_generate_response_with_llm_pipeline(
        self, extractor_with_llm_pipeline
    ):
        """Test response generation with llm_pipeline fallback."""
        response = await extractor_with_llm_pipeline._generate_response("Prompt text")

        assert "pro" in response


class TestExtractorFactory:
    """Tests for extractor factory function."""

    def test_create_extractor_factory(self):
        """Test the factory function creates extractor."""
        from src.perspective.extractor import create_extractor

        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        extractor = create_extractor(mock_chat, config, logger)

        assert extractor is not None
        assert extractor.chat_engine is not None


class TestExtractorNoValidMethod:
    """Tests for ChatEngine without valid generation methods."""

    @pytest.mark.asyncio
    async def test_generate_response_no_valid_method_raises(self):
        """Test RuntimeError when no generation method available."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        del mock_chat.generate_answer_async
        del mock_chat.generate_answer
        del mock_chat.llm_pipeline

        extractor = PerspectiveExtractor(mock_chat, config, logger)

        with pytest.raises(
            RuntimeError, match="does not have a valid generation method"
        ):
            await extractor._generate_response("test prompt")


class TestExtractorBatchCached:
    """Tests for batch extraction with cached results."""

    @pytest.fixture
    def extractor_with_cache(self):
        """Create extractor with cache enabled."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = True
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value='{"perspective": "pro", "confidence": 0.8}'
        )

        return PerspectiveExtractor(mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_extract_batch_returns_cached_results(self, extractor_with_cache):
        """Test batch extraction returns cached results without LLM call."""
        text = "Unique cached text for batch test"

        await extractor_with_cache.extract_single(
            text=text,
            chunk_id="first_call",
            source_type="arxiv",
        )

        extractor_with_cache.chat_engine.generate_answer_async.reset_mock()

        chunks = [{"text": text, "chunk_id": "cached_chunk"}]
        results = await extractor_with_cache.extract_batch(chunks)

        assert len(results) == 1
        assert results[0].chunk_id == "cached_chunk"
        extractor_with_cache.chat_engine.generate_answer_async.assert_not_called()


class TestExtractorGenerateSync:
    """Tests for _generate_sync method."""

    def test_generate_sync_pipeline_none_raises(self):
        """Test RuntimeError when LLM pipeline is None."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.llm_pipeline = None

        extractor = PerspectiveExtractor(mock_chat, config, logger)

        with pytest.raises(RuntimeError, match="LLM pipeline not initialized"):
            extractor._generate_sync("test prompt")

    @pytest.mark.asyncio
    async def test_generate_response_sync_generate_answer_fallback(self):
        """Test response generation with sync generate_answer fallback."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        del mock_chat.generate_answer_async
        del mock_chat.llm_pipeline
        mock_chat.generate_answer = MagicMock(
            return_value='{"perspective": "neutral", "confidence": 0.6}'
        )

        extractor = PerspectiveExtractor(mock_chat, config, logger)

        response = await extractor._generate_response("test prompt")

        assert "neutral" in response
        mock_chat.generate_answer.assert_called_once()


class TestExtractorParseException:
    """Tests for parse exception handling."""

    def test_parse_single_response_exception_returns_unclassified(self):
        """Test _parse_single_response returns unclassified on exception."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        extractor = PerspectiveExtractor(mock_chat, config, logger)

        result = extractor._parse_single_response(
            '{"perspective": "pro", "confidence": "not_a_number"}',
            "test_chunk",
            "arxiv",
        )

        assert result.perspective_type == PerspectiveType.UNCLASSIFIED.value
        assert result.confidence == 0.0
        assert result.chunk_id == "test_chunk"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
