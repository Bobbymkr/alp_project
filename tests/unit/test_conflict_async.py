"""
Async Unit Tests for Conflict Detector

Tests async conflict detection paths.

Run: pytest tests/unit/test_conflict_async.py -v
"""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.conflict import ConflictDetector, ConflictDetectionConfig
from src.perspective.models import PerspectiveType
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
    MockEmbedder,
    MockChatEngine,
    FIXED_EMBEDDINGS,
    MOCK_LLM_RESPONSES,
)


class TestConflictDetectorAsync:
    """Tests for async conflict detection methods."""

    @pytest.fixture
    def detector_with_async_mocks(self):
        """Create detector with async mock chat engine."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_embedder = MockEmbedder()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=MOCK_LLM_RESPONSES["contradict"]
        )
        mock_chat.generate_answer = MagicMock(
            return_value=MOCK_LLM_RESPONSES["contradict"]
        )

        return ConflictDetector(mock_embedder, mock_chat, config, logger)

    @pytest.mark.asyncio
    async def test_verify_contradiction_true(self, detector_with_async_mocks):
        """Test contradiction verification returns True."""
        result = await detector_with_async_mocks._verify_contradiction(
            "Coffee is healthy.", "Coffee is harmful."
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_verify_contradiction_different_viewpoint(
        self, detector_with_async_mocks
    ):
        """Test different viewpoint returns False."""
        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=MOCK_LLM_RESPONSES["different_viewpoint"]
        )

        detector_with_async_mocks.chat_engine = mock_chat

        result = await detector_with_async_mocks._verify_contradiction(
            "Coffee has antioxidants.", "Coffee can cause anxiety."
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_verify_contradiction_from_cache(self):
        """Test verification uses cache."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["cache_enabled"] = False
        logger = create_test_logger()

        detector = ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

        import hashlib

        cache_key = hashlib.sha256("cached a|||cached b".encode()).hexdigest()[:16]
        detector._conflict_cache[cache_key] = True

        result = await detector._verify_contradiction("cached a", "cached b")

        assert result is True

    @pytest.mark.asyncio
    async def test_detect_conflicts_empty_chunks(self, detector_with_async_mocks):
        """Test conflict detection with empty chunks."""
        results = await detector_with_async_mocks.detect_conflicts([], domain="test")

        assert results == []

    @pytest.mark.asyncio
    async def test_detect_conflicts_single_chunk(self, detector_with_async_mocks):
        """Test conflict detection with single chunk returns empty."""
        chunks = [
            {
                "chunk_id": "c1",
                "text": "Only one chunk",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": FIXED_EMBEDDINGS["pro_1"],
            }
        ]

        results = await detector_with_async_mocks.detect_conflicts(
            chunks, domain="test"
        )

        assert results == []

    @pytest.mark.asyncio
    async def test_detect_conflicts_with_embeddings(self, detector_with_async_mocks):
        """Test conflict detection with pre-computed embeddings."""
        chunks = [
            {
                "chunk_id": "c1",
                "text": "Pro statement about topic X",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": FIXED_EMBEDDINGS["pro_1"],
            },
            {
                "chunk_id": "c2",
                "text": "Con statement about topic X",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": FIXED_EMBEDDINGS["con_1"],
            },
        ]

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=json.dumps(
                {
                    "result": "DIFFERENT_VIEWPOINT",
                    "confidence": 0.8,
                    "reason": "Different aspects",
                }
            )
        )
        detector_with_async_mocks.chat_engine = mock_chat

        results = await detector_with_async_mocks.detect_conflicts(
            chunks, domain="test"
        )

        assert isinstance(results, list)


class TestConflictDetectorCacheFile:
    """Tests for conflict cache file operations."""

    @pytest.mark.asyncio
    async def test_verify_contradiction_writes_cache_file(self):
        """Test that verification writes to cache file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["conflict_detection"]["cache_enabled"] = True
            config["perspectives"]["conflict_detection"]["cache_dir"] = tmpdir
            logger = create_test_logger()

            mock_chat = MagicMock()
            mock_chat.generate_answer_async = AsyncMock(
                return_value=MOCK_LLM_RESPONSES["contradict"]
            )

            detector = ConflictDetector(MockEmbedder(), mock_chat, config, logger)

            await detector._verify_contradiction("unique text a", "unique text b")

            import hashlib

            cache_key = hashlib.sha256(
                "unique text a|||unique text b".encode()
            ).hexdigest()[:16]
            cache_file = Path(tmpdir) / f"{cache_key}.json"

            assert cache_file.exists()

    @pytest.mark.asyncio
    async def test_verify_contradiction_cache_write_error(self):
        """Test that cache write errors are handled gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["conflict_detection"]["cache_enabled"] = True
            config["perspectives"]["conflict_detection"]["cache_dir"] = tmpdir
            logger = create_test_logger()

            mock_chat = MagicMock()
            mock_chat.generate_answer_async = AsyncMock(
                return_value=MOCK_LLM_RESPONSES["contradict"]
            )

            detector = ConflictDetector(MockEmbedder(), mock_chat, config, logger)

            with patch("builtins.open", side_effect=PermissionError("No write")):
                result = await detector._verify_contradiction("text a", "text b")

                assert result is True

    @pytest.mark.asyncio
    async def test_verify_contradiction_cache_read_error(self):
        """Test that cache read errors are handled gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["conflict_detection"]["cache_enabled"] = True
            config["perspectives"]["conflict_detection"]["cache_dir"] = tmpdir
            logger = create_test_logger()

            mock_chat = MagicMock()
            mock_chat.generate_answer_async = AsyncMock(
                return_value=MOCK_LLM_RESPONSES["contradict"]
            )

            detector = ConflictDetector(MockEmbedder(), mock_chat, config, logger)

            import hashlib

            cache_key = hashlib.sha256("text a|||text b".encode()).hexdigest()[:16]
            cache_file = Path(tmpdir) / f"{cache_key}.json"
            cache_file.write_text("corrupt content")

            with patch("builtins.open", side_effect=PermissionError("No read")):
                result = await detector._verify_contradiction("text a", "text b")

                assert result is True


class TestConflictDetectorExceptionHandling:
    """Tests for exception handling in async methods."""

    @pytest.mark.asyncio
    async def test_verify_contradiction_exception_returns_false(self):
        """Test that exceptions return False."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(side_effect=Exception("LLM error"))

        detector = ConflictDetector(MockEmbedder(), mock_chat, config, logger)

        result = await detector._verify_contradiction("text a", "text b")

        assert result is False

    @pytest.mark.asyncio
    async def test_cluster_by_similarity_generates_embeddings(self):
        """Test clustering generates embeddings when missing."""
        config = create_test_config()
        logger = create_test_logger()

        mock_embedder = MagicMock()
        mock_embedder.generate_embeddings = MagicMock(
            return_value=[
                [0.5] * 384,
                [0.5] * 384,
            ]
        )

        mock_chat = MagicMock()

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        chunks = [
            {"chunk_id": "c1", "text": "text 1", "perspective_type": "pro"},
            {"chunk_id": "c2", "text": "text 2", "perspective_type": "con"},
        ]

        clusters = await detector._cluster_by_similarity(chunks)

        assert isinstance(clusters, list)


class TestConflictDetectorMainLoop:
    """Tests for the main detect_conflicts loop."""

    @pytest.mark.asyncio
    async def test_detect_conflicts_with_pro_and_con(self):
        """Test conflict detection with pro and con chunks triggers verification."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["min_chunks_per_cluster"] = 2
        config["perspectives"]["conflict_detection"]["similarity_threshold"] = 0.3
        logger = create_test_logger()

        mock_embedder = MockEmbedder()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=json.dumps(
                {
                    "result": "CONTRADICT",
                    "confidence": 0.85,
                    "reason": "Direct opposition",
                }
            )
        )

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        similar_embedding = [0.9] * 384
        chunks = [
            {
                "chunk_id": "pro_1",
                "text": "Coffee is beneficial for health",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": similar_embedding,
            },
            {
                "chunk_id": "con_1",
                "text": "Coffee is harmful for health",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": similar_embedding,
            },
        ]

        results = await detector.detect_conflicts(chunks, domain="health")

        assert len(results) >= 1
        assert results[0].domain == "health"

    @pytest.mark.asyncio
    async def test_detect_conflicts_no_pro_chunks(self):
        """Test that clusters without pro chunks are skipped."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["min_chunks_per_cluster"] = 1
        logger = create_test_logger()

        mock_embedder = MockEmbedder()
        mock_chat = MagicMock()

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        similar_embedding = [0.9] * 384
        chunks = [
            {
                "chunk_id": "con_1",
                "text": "Risk statement",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": similar_embedding,
            },
            {
                "chunk_id": "con_2",
                "text": "Another risk statement",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": similar_embedding,
            },
        ]

        results = await detector.detect_conflicts(chunks, domain="test")

        assert results == []

    @pytest.mark.asyncio
    async def test_detect_conflicts_no_con_chunks(self):
        """Test that clusters without con chunks are skipped."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["min_chunks_per_cluster"] = 1
        logger = create_test_logger()

        mock_embedder = MockEmbedder()
        mock_chat = MagicMock()

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        similar_embedding = [0.9] * 384
        chunks = [
            {
                "chunk_id": "pro_1",
                "text": "Benefit statement",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": similar_embedding,
            },
        ]

        results = await detector.detect_conflicts(chunks, domain="test")

        assert results == []

    @pytest.mark.asyncio
    async def test_detect_conflicts_max_clusters_limit(self):
        """Test that detection stops at max clusters limit."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["max_clusters_per_domain"] = 1
        config["perspectives"]["conflict_detection"]["min_chunks_per_cluster"] = 2
        config["perspectives"]["conflict_detection"]["similarity_threshold"] = 0.3
        logger = create_test_logger()

        mock_embedder = MockEmbedder()

        mock_chat = MagicMock()
        mock_chat.generate_answer_async = AsyncMock(
            return_value=json.dumps(
                {"result": "CONTRADICT", "confidence": 0.85, "reason": "Test"}
            )
        )

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        similar_embedding = [0.9] * 384
        chunks = [
            {
                "chunk_id": "pro_1",
                "text": "Pro statement 1",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": similar_embedding,
            },
            {
                "chunk_id": "con_1",
                "text": "Con statement 1",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": similar_embedding,
            },
            {
                "chunk_id": "pro_2",
                "text": "Pro statement 2",
                "perspective_type": PerspectiveType.PRO.value,
                "embedding": similar_embedding,
            },
            {
                "chunk_id": "con_2",
                "text": "Con statement 2",
                "perspective_type": PerspectiveType.CON.value,
                "embedding": similar_embedding,
            },
        ]

        results = await detector.detect_conflicts(chunks, domain="test")

        assert len(results) <= 1

    @pytest.mark.asyncio
    async def test_verify_contradiction_sync_fallback(self):
        """Test verification falls back to sync generate_answer."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["cache_enabled"] = False
        logger = create_test_logger()

        mock_chat = MagicMock()
        del mock_chat.generate_answer_async
        mock_chat.generate_answer = MagicMock(
            return_value=json.dumps(
                {"result": "CONTRADICT", "confidence": 0.8, "reason": "Test"}
            )
        )

        detector = ConflictDetector(MockEmbedder(), mock_chat, config, logger)

        result = await detector._verify_contradiction("text a", "text b")

        assert result is True


class TestConflictDetectorFactory:
    """Tests for conflict detector factory function."""

    def test_create_conflict_detector_factory(self):
        """Test the factory function creates detector."""
        from src.perspective.conflict import create_conflict_detector

        config = create_test_config()
        logger = create_test_logger()

        detector = create_conflict_detector(
            MockEmbedder(), MockChatEngine(), config, logger
        )

        assert detector is not None
        assert detector.embedder is not None
        assert detector.chat_engine is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
