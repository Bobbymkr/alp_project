"""
Unit Tests for PerspectiveExtractor

Tests the perspective extractor with mocked ChatEngine.

Run: pytest tests/unit/test_extractor.py -v
"""

import json
import os
import sys
import tempfile
from unittest.mock import MagicMock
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


class TestPerspectiveExtractorInit:
    """Tests for PerspectiveExtractor initialization."""

    def test_initialization(self):
        """Test extractor initialization."""
        config = create_test_config()
        logger = create_test_logger()
        mock_chat = MockChatEngine()

        extractor = PerspectiveExtractor(mock_chat, config, logger)

        assert extractor.batch_size == 10
        assert extractor.confidence_threshold == 0.6
        assert extractor.max_retries == 3
        assert extractor.cache.enabled is True

    def test_initialization_custom_config(self):
        """Test initialization with custom config."""
        config = create_test_config()
        config["perspectives"]["extraction_batch_size"] = 20
        config["perspectives"]["confidence_threshold"] = 0.8
        config["perspectives"]["max_retries"] = 5
        logger = create_test_logger()

        extractor = PerspectiveExtractor(MockChatEngine(), config, logger)

        assert extractor.batch_size == 20
        assert extractor.confidence_threshold == 0.8
        assert extractor.max_retries == 5

    def test_initialization_cache_disabled(self):
        """Test initialization with cache disabled."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()

        extractor = PerspectiveExtractor(MockChatEngine(), config, logger)

        assert extractor.cache.enabled is False


class TestPerspectiveExtractorParsing:
    """Tests for response parsing methods."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for parsing tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_parse_single_response_valid_json_pro(self, extractor):
        """Test parsing valid JSON response for pro."""
        response = MOCK_LLM_RESPONSES["pro_valid"]

        result = extractor._parse_single_response(response, "parse_001", "arxiv")

        assert result.perspective_type == "pro"
        assert result.stance == "supportive"
        assert result.confidence == 0.92
        assert "investing" in result.topics

    def test_parse_single_response_valid_json_con(self, extractor):
        """Test parsing valid JSON response for con."""
        response = MOCK_LLM_RESPONSES["con_valid"]

        result = extractor._parse_single_response(response, "parse_con", "web")

        assert result.perspective_type == "con"
        assert result.stance == "critical"

    def test_parse_single_response_valid_json_neutral(self, extractor):
        """Test parsing valid JSON response for neutral."""
        response = MOCK_LLM_RESPONSES["neutral_valid"]

        result = extractor._parse_single_response(response, "parse_neutral", "pdf")

        assert result.perspective_type == "neutral"
        assert result.stance == "neutral"

    def test_parse_single_response_with_viewpoint(self, extractor):
        """Test parsing response with viewpoint name."""
        response = json.dumps(
            {
                "perspective": "viewpoint_a",
                "stance": "neutral",
                "confidence": 0.85,
                "viewpoint_name": "Keynesian Economics",
                "topics": ["economics"],
                "claims": ["test claim"],
            }
        )

        result = extractor._parse_single_response(response, "view_001", "pdf")

        assert result.perspective_type == "viewpoint_a"

    def test_parse_single_response_malformed_returns_neutral(self, extractor):
        """Test handling malformed response returns neutral."""
        response = MOCK_LLM_RESPONSES["malformed"]

        result = extractor._parse_single_response(response, "mal_001", "web")

        assert result.perspective_type == PerspectiveType.NEUTRAL.value

    def test_parse_single_response_empty_json(self, extractor):
        """Test handling empty JSON object."""
        response = "{}"

        result = extractor._parse_single_response(response, "empty", "web")

        assert result.perspective_type == PerspectiveType.NEUTRAL.value
        assert result.stance == StanceType.NEUTRAL.value

    def test_parse_single_response_missing_perspective(self, extractor):
        """Test handling response missing perspective field."""
        response = json.dumps({"stance": "supportive", "confidence": 0.8})

        result = extractor._parse_single_response(response, "no_persp", "web")

        assert result.perspective_type == PerspectiveType.NEUTRAL.value

    def test_parse_single_response_invalid_perspective_normalized(self, extractor):
        """Test handling invalid perspective value gets normalized."""
        response = json.dumps(
            {"perspective": "invalid_type", "stance": "neutral", "confidence": 0.5}
        )

        result = extractor._parse_single_response(response, "invalid", "arxiv")

        assert result.perspective_type == PerspectiveType.NEUTRAL.value

    def test_parse_single_response_topics_as_string(self, extractor):
        """Test handling topics as comma-separated string."""
        response = json.dumps(
            {
                "perspective": "pro",
                "stance": "supportive",
                "confidence": 0.8,
                "topics": "finance, investing, markets",
            }
        )

        result = extractor._parse_single_response(response, "topics_str", "web")

        assert len(result.topics) == 3

    def test_parse_single_response_claims_as_string(self, extractor):
        """Test handling claims as comma-separated string."""
        response = json.dumps(
            {
                "perspective": "pro",
                "stance": "supportive",
                "confidence": 0.8,
                "claims": "claim one, claim two",
            }
        )

        result = extractor._parse_single_response(response, "claims_str", "web")

        assert len(result.key_claims) == 2


class TestPerspectiveExtractorNormalize:
    """Tests for normalization methods."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for normalization tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_normalize_perspective_pro_variants(self, extractor):
        """Test normalizing pro perspective variants."""
        assert extractor._normalize_perspective("pro") == "pro"
        assert extractor._normalize_perspective("support") == "pro"
        assert extractor._normalize_perspective("supporting") == "pro"
        assert extractor._normalize_perspective("positive") == "pro"
        assert extractor._normalize_perspective("PRO") == "pro"

    def test_normalize_perspective_con_variants(self, extractor):
        """Test normalizing con perspective variants."""
        assert extractor._normalize_perspective("con") == "con"
        assert extractor._normalize_perspective("oppose") == "con"
        assert extractor._normalize_perspective("opposing") == "con"
        assert extractor._normalize_perspective("negative") == "con"

    def test_normalize_perspective_neutral_variants(self, extractor):
        """Test normalizing neutral perspective variants."""
        assert extractor._normalize_perspective("neutral") == "neutral"
        assert extractor._normalize_perspective("factual") == "neutral"
        assert extractor._normalize_perspective("informational") == "neutral"

    def test_normalize_perspective_viewpoint_variants(self, extractor):
        """Test normalizing viewpoint perspective variants."""
        assert extractor._normalize_perspective("viewpoint_a") == "viewpoint_a"
        assert extractor._normalize_perspective("viewpoint_b") == "viewpoint_b"

    def test_normalize_perspective_unknown_returns_neutral(self, extractor):
        """Test unknown perspective returns neutral."""
        assert extractor._normalize_perspective("unknown") == "neutral"
        assert extractor._normalize_perspective("random") == "neutral"

    def test_normalize_stance_supportive_variants(self, extractor):
        """Test normalizing supportive stance variants."""
        assert extractor._normalize_stance("supportive") == "supportive"
        assert extractor._normalize_stance("support") == "supportive"
        assert extractor._normalize_stance("positive") == "supportive"

    def test_normalize_stance_critical_variants(self, extractor):
        """Test normalizing critical stance variants."""
        assert extractor._normalize_stance("critical") == "critical"
        assert extractor._normalize_stance("criticize") == "critical"
        assert extractor._normalize_stance("negative") == "critical"

    def test_normalize_stance_skeptical_variants(self, extractor):
        """Test normalizing skeptical stance variants."""
        assert extractor._normalize_stance("skeptical") == "skeptical"
        assert extractor._normalize_stance("skeptic") == "skeptical"
        assert extractor._normalize_stance("questioning") == "skeptical"

    def test_normalize_stance_neutral_variants(self, extractor):
        """Test normalizing neutral stance variants."""
        assert extractor._normalize_stance("neutral") == "neutral"
        assert extractor._normalize_stance("balanced") == "neutral"

    def test_normalize_stance_unknown_returns_neutral(self, extractor):
        """Test unknown stance returns neutral."""
        assert extractor._normalize_stance("unknown") == "neutral"


class TestPerspectiveExtractorUtility:
    """Tests for utility methods."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for utility tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_needs_manual_review_high_confidence(self, extractor):
        """Test manual review decision for high confidence."""
        result = ExtractionResult(
            chunk_id="high_conf",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.95,
        )

        needs_review = extractor.needs_manual_review(result)

        assert needs_review is False

    def test_needs_manual_review_low_confidence(self, extractor):
        """Test manual review decision for low confidence."""
        result = ExtractionResult(
            chunk_id="low_conf",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.3,
        )

        needs_review = extractor.needs_manual_review(result)

        assert needs_review is True

    def test_needs_manual_review_unclassified(self, extractor):
        """Test manual review for unclassified."""
        result = ExtractionResult(
            chunk_id="unclass",
            perspective_type=PerspectiveType.UNCLASSIFIED.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.5,
        )

        needs_review = extractor.needs_manual_review(result)

        assert needs_review is True

    def test_needs_manual_review_at_threshold(self, extractor):
        """Test manual review at threshold."""
        result = ExtractionResult(
            chunk_id="at_threshold",
            perspective_type=PerspectiveType.NEUTRAL.value,
            stance=StanceType.NEUTRAL.value,
            confidence=0.6,
        )

        needs_review = extractor.needs_manual_review(result)

        assert needs_review is False


class TestExtractKeyValueFields:
    """Tests for key-value field extraction."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for extraction tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_extract_from_text(self, extractor):
        """Test extracting fields from text format."""
        text = "perspective: pro\nstance: supportive\nconfidence: 0.85"

        result = extractor._extract_key_value_fields(text)

        assert result.get("perspective") == "pro"
        assert result.get("stance") == "supportive"
        assert result.get("confidence") == "0.85"

    def test_extract_empty_text(self, extractor):
        """Test extracting from empty text."""
        result = extractor._extract_key_value_fields("")

        assert result == {}

    def test_extract_with_topics(self, extractor):
        """Test extracting topics field."""
        text = "perspective: pro\ntopics: [finance, investing]"

        result = extractor._extract_key_value_fields(text)

        assert result.get("perspective") == "pro"

    def test_extract_with_claims(self, extractor):
        """Test extracting claims field."""
        text = "perspective: con\nclaims: [risk, volatility]"

        result = extractor._extract_key_value_fields(text)

        assert result.get("perspective") == "con"


class TestPerspectiveExtractorBatch:
    """Tests for batch processing methods."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for batch tests."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_parse_batch_response_valid(self, extractor):
        """Test parsing valid batch response."""
        response = json.dumps(
            [
                {
                    "perspective": "pro",
                    "stance": "supportive",
                    "confidence": 0.8,
                    "topics": ["finance"],
                },
                {
                    "perspective": "con",
                    "stance": "critical",
                    "confidence": 0.7,
                    "topics": ["risk"],
                },
            ]
        )

        results = extractor._parse_batch_response(response, [0, 1], ["text1", "text2"])

        assert len(results) == 2
        assert results[0][1].perspective_type == "pro"
        assert results[1][1].perspective_type == "con"

    def test_parse_batch_response_partial(self, extractor):
        """Test parsing batch response with partial results."""
        response = json.dumps(
            [{"perspective": "pro", "stance": "supportive", "confidence": 0.8}]
        )

        results = extractor._parse_batch_response(response, [0, 1], ["text1", "text2"])

        assert len(results) == 2
        found_indices = [r[0] for r in results]
        assert 0 in found_indices
        assert 1 in found_indices

    def test_parse_batch_response_empty(self, extractor):
        """Test parsing empty batch response."""
        response = "{}"

        results = extractor._parse_batch_response(response, [0], ["text1"])

        assert len(results) == 1
        assert results[0][1].perspective_type == PerspectiveType.UNCLASSIFIED.value

    def test_parse_batch_response_malformed(self, extractor):
        """Test parsing malformed batch response."""
        results = extractor._parse_batch_response("not json", [0], ["text1"])

        assert len(results) == 1
        assert results[0][1].perspective_type == PerspectiveType.UNCLASSIFIED.value


class TestPerspectiveExtractorEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for edge case tests."""
        config = create_test_config()
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_parse_single_response_with_markdown(self, extractor):
        """Test parsing response with markdown code blocks."""
        response = '```json\n{"perspective": "pro", "stance": "supportive", "confidence": 0.85}\n```'

        result = extractor._parse_single_response(response, "md_001", "web")

        assert result.perspective_type == "pro"

    def test_parse_single_response_with_extra_text(self, extractor):
        """Test parsing response with extra text before JSON."""
        response = 'Here is my analysis: {"perspective": "con", "stance": "critical", "confidence": 0.75}'

        result = extractor._parse_single_response(response, "extra_001", "pdf")

        assert result.perspective_type == "con"

    def test_normalize_perspective_uppercase(self, extractor):
        """Test normalizing uppercase perspective."""
        assert extractor._normalize_perspective("PRO") == "pro"
        assert extractor._normalize_perspective("CON") == "con"
        assert extractor._normalize_perspective("NEUTRAL") == "neutral"

    def test_normalize_perspective_mixed_case(self, extractor):
        """Test normalizing mixed case perspective."""
        assert extractor._normalize_perspective("Pro") == "pro"
        assert extractor._normalize_perspective("Con") == "con"

    def test_normalize_perspective_whitespace(self, extractor):
        """Test normalizing perspective with whitespace."""
        assert extractor._normalize_perspective(" pro ") == "pro"
        assert extractor._normalize_perspective("  con  ") == "con"

    def test_normalize_stance_uppercase(self, extractor):
        """Test normalizing uppercase stance."""
        assert extractor._normalize_stance("SUPPORTIVE") == "supportive"
        assert extractor._normalize_stance("CRITICAL") == "critical"

    def test_parse_with_valid_confidence(self, extractor):
        """Test parsing with valid confidence value."""
        response = json.dumps(
            {"perspective": "pro", "stance": "supportive", "confidence": 0.85}
        )

        result = extractor._parse_single_response(response, "valid_conf", "web")

        assert result.confidence == 0.85

    def test_parse_with_zero_confidence(self, extractor):
        """Test handling zero confidence value."""
        response = json.dumps(
            {"perspective": "pro", "stance": "supportive", "confidence": 0.0}
        )

        result = extractor._parse_single_response(response, "zero_conf", "pdf")

        assert result.confidence == 0.0

    def test_parse_with_perfect_confidence(self, extractor):
        """Test handling perfect confidence value."""
        response = json.dumps(
            {"perspective": "pro", "stance": "supportive", "confidence": 1.0}
        )

        result = extractor._parse_single_response(response, "perfect_conf", "arxiv")

        assert result.confidence == 1.0

    def test_parse_exception_returns_neutral(self, extractor):
        """Test that parse exception returns neutral."""
        result = extractor._parse_single_response("not json at all {{{", "exc", "web")

        assert result.perspective_type == PerspectiveType.NEUTRAL.value


class TestPerspectiveExtractorBatchParse:
    """Tests for batch response parsing edge cases."""

    @pytest.fixture
    def extractor(self):
        """Create extractor for batch parse tests."""
        config = create_test_config()
        config["perspectives"]["cache_enabled"] = False
        logger = create_test_logger()
        return PerspectiveExtractor(MockChatEngine(), config, logger)

    def test_parse_batch_response_missing_index(self, extractor):
        """Test batch parse with missing index uses fallback."""
        response = json.dumps(
            [
                {
                    "perspective": "pro",
                    "stance": "supportive",
                    "confidence": 0.8,
                    "index": 99,
                }
            ]
        )

        results = extractor._parse_batch_response(response, [0, 1], ["text1", "text2"])

        assert len(results) == 2
        assert all(r[1].perspective_type in ["pro", "unclassified"] for r in results)

    def test_parse_batch_response_with_string_topics(self, extractor):
        """Test batch parse with string topics."""
        response = json.dumps(
            [
                {
                    "perspective": "pro",
                    "stance": "supportive",
                    "confidence": 0.8,
                    "topics": "topic1, topic2",
                }
            ]
        )

        results = extractor._parse_batch_response(response, [0], ["text1"])

        assert len(results) >= 1
        assert "topic1" in results[0][1].topics

    def test_parse_batch_response_with_string_claims(self, extractor):
        """Test batch parse with string claims."""
        response = json.dumps(
            [
                {
                    "perspective": "pro",
                    "stance": "supportive",
                    "confidence": 0.8,
                    "claims": "claim1, claim2",
                }
            ]
        )

        results = extractor._parse_batch_response(response, [0], ["text1"])

        assert len(results) >= 1
        assert "claim1" in results[0][1].key_claims


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
