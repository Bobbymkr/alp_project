"""
Unit Tests for ExtractionCache

Tests the file-based cache for perspective extraction results.

Run: pytest tests/unit/test_extraction_cache.py -v
"""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.extractor import ExtractionCache
from src.perspective.models import ExtractionResult, PerspectiveType, StanceType


class TestExtractionCache:
    """Tests for ExtractionCache class."""

    def test_cache_disabled_returns_none(self, temp_cache_dir):
        """Test cache returns None when disabled."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=False)

        result = cache.get("any text")

        assert result is None

    def test_cache_set_and_get(self, temp_cache_dir):
        """Test storing and retrieving from cache."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        original = ExtractionResult(
            chunk_id="test_001",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.85,
            topics=["test"],
            key_claims=["claim 1"],
        )

        cache.set("test text content", original)
        retrieved = cache.get("test text content")

        assert retrieved is not None
        assert retrieved.chunk_id == "test_001"
        assert retrieved.perspective_type == PerspectiveType.PRO.value
        assert retrieved.confidence == 0.85

    def test_cache_get_nonexistent(self, temp_cache_dir):
        """Test getting non-existent cache entry."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        result = cache.get("nonexistent text")

        assert result is None

    def test_cache_overwrite(self, temp_cache_dir):
        """Test overwriting existing cache entry."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        first = ExtractionResult(
            chunk_id="first",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.7,
        )

        second = ExtractionResult(
            chunk_id="second",
            perspective_type=PerspectiveType.CON.value,
            stance=StanceType.CRITICAL.value,
            confidence=0.9,
        )

        cache.set("same text", first)
        cache.set("same text", second)

        result = cache.get("same text")

        assert result.chunk_id == "second"
        assert result.perspective_type == PerspectiveType.CON.value
        assert result.confidence == 0.9

    def test_cache_path_deterministic(self, temp_cache_dir):
        """Test cache path is deterministic for same text."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        path1 = cache._get_cache_path("identical text")
        path2 = cache._get_cache_path("identical text")

        assert path1 == path2

    def test_cache_path_different_for_different_text(self, temp_cache_dir):
        """Test cache path differs for different text."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        path1 = cache._get_cache_path("text one")
        path2 = cache._get_cache_path("text two")

        assert path1 != path2

    def test_cache_creates_directory(self):
        """Test cache creates directory if not exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = os.path.join(tmpdir, "new_cache_dir")
            assert not os.path.exists(cache_dir)

            cache = ExtractionCache(cache_dir=cache_dir, enabled=True)

            assert os.path.exists(cache_dir)

    def test_cache_set_when_disabled(self, temp_cache_dir):
        """Test set does nothing when disabled."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=False)

        result = ExtractionResult(
            chunk_id="test",
            perspective_type=PerspectiveType.NEUTRAL.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.5,
        )

        cache.set("text", result)

        retrieved = cache.get("text")
        assert retrieved is None

    def test_cache_corrupted_file(self, temp_cache_dir):
        """Test handling corrupted cache file."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        text = "test text for corruption"
        cache_path = cache._get_cache_path(text)

        with open(cache_path, "w") as f:
            f.write("not valid json {{{")

        result = cache.get(text)

        assert result is None

    def test_cache_partial_data(self, temp_cache_dir):
        """Test handling partial data in cache file."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        text = "partial data test"
        cache_path = cache._get_cache_path(text)

        with open(cache_path, "w") as f:
            json.dump(
                {
                    "chunk_id": "partial",
                    "perspective_type": "pro",
                    "stance": "neutral",
                    "confidence": 0.5,
                },
                f,
            )

        result = cache.get(text)

        assert result is not None
        assert result.chunk_id == "partial"

    def test_cache_unicode_text(self, temp_cache_dir):
        """Test caching text with unicode characters."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        unicode_text = "Test with émojis 🎉 and ünïcödë"

        original = ExtractionResult(
            chunk_id="unicode_test",
            perspective_type=PerspectiveType.NEUTRAL.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.8,
        )

        cache.set(unicode_text, original)
        retrieved = cache.get(unicode_text)

        assert retrieved is not None
        assert retrieved.chunk_id == "unicode_test"

    def test_cache_very_long_text(self, temp_cache_dir):
        """Test caching very long text."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        long_text = "x" * 10000

        original = ExtractionResult(
            chunk_id="long_text",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.75,
        )

        cache.set(long_text, original)
        retrieved = cache.get(long_text)

        assert retrieved is not None
        assert retrieved.chunk_id == "long_text"

    def test_cache_empty_text(self, temp_cache_dir):
        """Test caching empty text."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        original = ExtractionResult(
            chunk_id="empty",
            perspective_type=PerspectiveType.UNCLASSIFIED.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.0,
        )

        cache.set("", original)
        retrieved = cache.get("")

        assert retrieved is not None

    def test_cache_all_perspective_types(self, temp_cache_dir):
        """Test caching all perspective types."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        types = [
            (PerspectiveType.PRO, StanceType.SUPPORTIVE),
            (PerspectiveType.CON, StanceType.CRITICAL),
            (PerspectiveType.NEUTRAL, StanceType.NEUTRAL),
            (PerspectiveType.VIEWPOINT_A, StanceType.SKEPTICAL),
            (PerspectiveType.VIEWPOINT_B, StanceType.NEUTRAL),
            (PerspectiveType.UNCLASSIFIED, StanceType.NEUTRAL),
        ]

        for i, (ptype, stance) in enumerate(types):
            text = f"test text {i}"
            result = ExtractionResult(
                chunk_id=f"chunk_{i}",
                perspective_type=ptype.value,
                stance=stance.value,
                confidence=0.5 + i * 0.1,
            )

            cache.set(text, result)
            retrieved = cache.get(text)

            assert retrieved.perspective_type == ptype.value
            assert retrieved.stance == stance.value

    def test_cache_file_extension(self, temp_cache_dir):
        """Test cache files have .json extension."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        path = cache._get_cache_path("test")

        assert path.suffix == ".json"

    def test_cache_path_hash_length(self, temp_cache_dir):
        """Test cache path uses 16 character hash."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        path = cache._get_cache_path("test")

        hash_part = path.stem
        assert len(hash_part) == 16


class TestExtractionCacheEdgeCases:
    """Edge case tests for ExtractionCache."""

    def test_cache_concurrent_access(self, temp_cache_dir):
        """Test cache handles concurrent-like access patterns."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        for i in range(100):
            text = f"concurrent test {i}"
            result = ExtractionResult(
                chunk_id=f"chunk_{i}",
                perspective_type=PerspectiveType.NEUTRAL.value,
                stance=StanceType.NEUTRAL.value,
                confidence=i / 100.0,
            )
            cache.set(text, result)

        for i in range(100):
            text = f"concurrent test {i}"
            result = cache.get(text)
            assert result is not None
            assert result.chunk_id == f"chunk_{i}"

    def test_cache_whitespace_variations(self, temp_cache_dir):
        """Test cache handles whitespace variations."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        texts = [
            "test text",
            "test text ",
            " test text",
            "test  text",
            "\ttest text\t",
        ]

        for i, text in enumerate(texts):
            result = ExtractionResult(
                chunk_id=f"ws_{i}",
                perspective_type=PerspectiveType.NEUTRAL.value,
                stance=StanceType.NEUTRAL.value,
                confidence=0.5,
            )
            cache.set(text, result)

        for i, text in enumerate(texts):
            result = cache.get(text)
            assert result.chunk_id == f"ws_{i}"

    def test_cache_write_error_handled(self, temp_cache_dir):
        """Test that write errors are handled gracefully."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        result = ExtractionResult(
            chunk_id="test",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.8,
        )

        with patch("builtins.open", side_effect=PermissionError("No write access")):
            cache.set("test text", result)

    def test_cache_read_error_handled(self, temp_cache_dir):
        """Test that read errors are handled gracefully."""
        cache = ExtractionCache(cache_dir=temp_cache_dir, enabled=True)

        text = "read error test"
        cache_path = cache._get_cache_path(text)
        cache_path.write_text("some content")

        with patch("builtins.open", side_effect=PermissionError("No read access")):
            result = cache.get(text)

            assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
