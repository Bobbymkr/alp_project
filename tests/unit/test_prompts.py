"""
Unit Tests for Perspective Prompts Module

Tests all prompt building functions.

Run: pytest tests/unit/test_prompts.py -v
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.prompts import (
    PERSPECTIVE_CLASSIFICATION_PROMPT,
    BATCH_CLASSIFICATION_PROMPT,
    CONFLICT_VERIFICATION_PROMPT,
    DOMAIN_EXTRACTION_PROMPT,
    PROMPT_TEMPLATES,
    build_classification_prompt,
    build_batch_prompt,
    build_conflict_prompt,
    build_domain_extraction_prompt,
)


class TestPromptConstants:
    """Tests for prompt constant definitions."""

    def test_perspective_classification_prompt_exists(self):
        """Test that classification prompt is defined."""
        assert PERSPECTIVE_CLASSIFICATION_PROMPT is not None
        assert "perspective" in PERSPECTIVE_CLASSIFICATION_PROMPT.lower()

    def test_batch_classification_prompt_exists(self):
        """Test that batch prompt is defined."""
        assert BATCH_CLASSIFICATION_PROMPT is not None
        assert "chunks" in BATCH_CLASSIFICATION_PROMPT.lower()

    def test_conflict_verification_prompt_exists(self):
        """Test that conflict prompt is defined."""
        assert CONFLICT_VERIFICATION_PROMPT is not None
        assert "contradict" in CONFLICT_VERIFICATION_PROMPT.lower()

    def test_domain_extraction_prompt_exists(self):
        """Test that domain extraction prompt is defined."""
        assert DOMAIN_EXTRACTION_PROMPT is not None
        assert "domains" in DOMAIN_EXTRACTION_PROMPT.lower()

    def test_prompt_templates_dict(self):
        """Test that PROMPT_TEMPLATES contains all prompts."""
        assert "classification" in PROMPT_TEMPLATES
        assert "batch" in PROMPT_TEMPLATES
        assert "conflict" in PROMPT_TEMPLATES
        assert "domain" in PROMPT_TEMPLATES


class TestBuildClassificationPrompt:
    """Tests for build_classification_prompt function."""

    def test_basic_prompt(self):
        """Test building basic classification prompt."""
        text = "This is a test text about investing."

        prompt = build_classification_prompt(text)

        assert text in prompt
        assert "General" in prompt

    def test_prompt_with_domain_context(self):
        """Test prompt with domain context."""
        text = "Index funds provide diversification."
        domain = "finance"

        prompt = build_classification_prompt(text, domain_context=domain)

        assert text in prompt
        assert domain in prompt

    def test_prompt_with_none_domain_context(self):
        """Test prompt with None domain context."""
        text = "Some text."

        prompt = build_classification_prompt(text, domain_context=None)

        assert "General" in prompt

    def test_prompt_contains_definitions(self):
        """Test that prompt contains perspective definitions."""
        prompt = build_classification_prompt("test")

        assert "pro:" in prompt.lower()
        assert "con:" in prompt.lower()
        assert "neutral:" in prompt.lower()


class TestBuildBatchPrompt:
    """Tests for build_batch_prompt function."""

    def test_single_chunk(self):
        """Test batch prompt with single chunk."""
        chunks = ["First chunk text"]

        prompt = build_batch_prompt(chunks)

        assert "[0]" in prompt
        assert "First chunk text" in prompt

    def test_multiple_chunks(self):
        """Test batch prompt with multiple chunks."""
        chunks = ["First chunk", "Second chunk", "Third chunk"]

        prompt = build_batch_prompt(chunks)

        assert "[0]" in prompt
        assert "[1]" in prompt
        assert "[2]" in prompt

    def test_chunk_truncation(self):
        """Test that long chunks are truncated."""
        long_chunk = "x" * 600
        chunks = [long_chunk]

        prompt = build_batch_prompt(chunks)

        assert "..." in prompt

    def test_short_chunk_not_truncated(self):
        """Test that short chunks are not truncated."""
        short_chunk = "Short text"
        chunks = [short_chunk]

        prompt = build_batch_prompt(chunks)

        assert "..." not in prompt

    def test_with_domain_context(self):
        """Test batch prompt with domain context."""
        chunks = ["Test chunk"]
        domain = "technology"

        prompt = build_batch_prompt(chunks, domain_context=domain)

        assert "Domain context: technology" in prompt

    def test_without_domain_context(self):
        """Test batch prompt without domain context."""
        chunks = ["Test chunk"]

        prompt = build_batch_prompt(chunks, domain_context=None)

        assert "Domain context:" not in prompt

    def test_empty_chunks(self):
        """Test batch prompt with empty chunks list."""
        prompt = build_batch_prompt([])

        assert prompt is not None


class TestBuildConflictPrompt:
    """Tests for build_conflict_prompt function."""

    def test_basic_conflict_prompt(self):
        """Test building basic conflict prompt."""
        statement_a = "Coffee is healthy."
        statement_b = "Coffee is harmful."

        prompt = build_conflict_prompt(statement_a, statement_b)

        assert statement_a in prompt
        assert statement_b in prompt

    def test_long_statements_truncated(self):
        """Test that long statements are truncated to 500 chars each."""
        long_statement = "x" * 600
        short_statement = "y" * 100

        prompt = build_conflict_prompt(long_statement, short_statement)

        assert "x" * 500 in prompt
        assert short_statement in prompt

    def test_prompt_contains_instructions(self):
        """Test that prompt contains contradiction instructions."""
        prompt = build_conflict_prompt("A", "B")

        assert "CONTRADICT" in prompt
        assert "DIFFERENT_VIEWPOINT" in prompt


class TestBuildDomainExtractionPrompt:
    """Tests for build_domain_extraction_prompt function."""

    def test_basic_prompt(self):
        """Test building basic domain extraction prompt."""
        text = "This article discusses machine learning algorithms."

        prompt = build_domain_extraction_prompt(text)

        assert text in prompt

    def test_long_text_truncated(self):
        """Test that long text is truncated."""
        long_text = "x" * 1500

        prompt = build_domain_extraction_prompt(long_text)

        assert len(prompt) < len(long_text) + 500

    def test_prompt_returns_json_instruction(self):
        """Test that prompt instructs JSON response."""
        prompt = build_domain_extraction_prompt("test text")

        assert "JSON" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
