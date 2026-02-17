"""
Integration Tests for Multi-Perspective Intelligence System

Tests cover:
- PerspectivePipelineIntegration workflow
- DomainRegistry lifecycle
- ConflictDetector detection
- Confidence calculation accuracy
- End-to-end perspective extraction

Run with: pytest tests/integration/test_perspective_flow.py -v
"""

import asyncio
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.confidence import (
    ConfidenceBreakdown,
    ConfidenceCalculator,
    ConfidenceWeights,
)
from src.perspective.domain import DomainRegistry
from src.perspective.models import (
    ConflictCluster,
    DomainConfig,
    DomainSource,
    DomainStatus,
    ExtractionResult,
    MultiPerspectiveResponse,
    PerspectiveMetadata,
    PerspectiveType,
    SourceAuthority,
    SourceStatus,
    SourceType,
    StanceType,
)
from src.perspective.integration import PerspectivePipelineIntegration


class TestConfidenceCalculation:
    """Tests for confidence calculation formula accuracy."""

    def test_confidence_formula_matches_spec(self):
        """
        Test that confidence formula matches specification:
        confidence = (
            vector_similarity * 0.25 +
            source_authority * 0.30 +
            extraction_quality * 0.25 +
            perspective_clarity * 0.20
        )
        """
        config = _create_test_config()
        logger = _create_test_logger()
        calculator = ConfidenceCalculator(config, logger)

        vector_sim = 0.85
        source_auth = 0.90
        extraction_q = 0.80
        clarity = 0.75

        expected = (
            (vector_sim * 0.25)
            + (source_auth * 0.30)
            + (extraction_q * 0.25)
            + (clarity * 0.20)
        )
        expected = round(expected, 2)

        result = calculator.calculate(
            vector_similarity=vector_sim,
            source_type="arxiv",
            extraction_quality=extraction_q,
            perspective_clarity=clarity,
        )

        assert abs(result - expected) < 0.01, f"Expected {expected}, got {result}"

    def test_confidence_weights_sum_to_one(self):
        """Test that default weights sum to 1.0."""
        weights = ConfidenceWeights()
        total = (
            weights.vector_similarity
            + weights.source_authority
            + weights.extraction_quality
            + weights.perspective_clarity
        )
        assert abs(total - 1.0) < 0.001

    def test_confidence_breakdown_components(self):
        """Test confidence breakdown returns all components."""
        config = _create_test_config()
        logger = _create_test_logger()
        calculator = ConfidenceCalculator(config, logger)

        breakdown = calculator.calculate_breakdown(
            vector_similarity=0.85,
            source_type="arxiv",
            extraction_quality=0.90,
            perspective_clarity=0.80,
        )

        assert isinstance(breakdown, ConfidenceBreakdown)
        assert breakdown.vector_similarity == 0.85
        assert breakdown.source_authority == 0.90
        assert breakdown.extraction_quality == 0.90
        assert breakdown.perspective_clarity == 0.80
        assert breakdown.weights == {
            "vector_similarity": 0.25,
            "source_authority": 0.30,
            "extraction_quality": 0.25,
            "perspective_clarity": 0.20,
        }

    @pytest.mark.parametrize(
        "source_type,expected_authority",
        [
            ("arxiv", 0.90),
            ("youtube_verified", 0.75),
            ("youtube_general", 0.60),
            ("pdf_academic", 0.80),
            ("pdf_general", 0.70),
            ("web", 0.50),
            ("audio", 0.55),
            ("video", 0.55),
            ("code", 0.65),
        ],
    )
    def test_source_authority_scores(self, source_type, expected_authority):
        """Test all source authority scores match spec."""
        config = _create_test_config()
        logger = _create_test_logger()
        calculator = ConfidenceCalculator(config, logger)

        result = calculator.calculate(
            vector_similarity=0.5,
            source_type=source_type,
            extraction_quality=0.5,
            perspective_clarity=0.5,
        )

        from src.perspective.models import SourceAuthority

        expected_score = (
            (0.5 * 0.25) + (expected_authority * 0.30) + (0.5 * 0.25) + (0.5 * 0.20)
        )
        assert abs(result - expected_score) < 0.01


class TestDomainRegistry:
    """Tests for DomainRegistry lifecycle."""

    @pytest.fixture
    def temp_domains_dir(self):
        """Create temporary domains directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def registry(self, temp_domains_dir):
        """Create DomainRegistry with temp directory."""
        config = _create_test_config()
        config["perspectives"]["domains"]["domains_dir"] = temp_domains_dir
        logger = _create_test_logger()
        return DomainRegistry(config, logger)

    def test_create_domain(self, registry):
        """Test domain creation."""
        domain = registry.create_domain(
            "finance",
            "Finance & Investing",
            "Personal finance and investment strategies",
            tags=["money", "investing"],
        )

        assert domain.domain_id == "finance"
        assert domain.name == "Finance & Investing"
        assert domain.description == "Personal finance and investment strategies"
        assert "money" in domain.tags
        assert domain.status == DomainStatus.REQUESTED.value

    def test_get_domain(self, registry):
        """Test retrieving domain."""
        registry.create_domain("tech", "Technology", "Tech domain")

        domain = registry.get_domain("tech")

        assert domain is not None
        assert domain.domain_id == "tech"

    def test_get_nonexistent_domain(self, registry):
        """Test retrieving non-existent domain returns None."""
        domain = registry.get_domain("nonexistent")
        assert domain is None

    def test_add_source(self, registry):
        """Test adding source to domain."""
        registry.create_domain("health", "Health", "Health domain")

        source = DomainSource(
            source_id="src_001",
            source_type="arxiv",
            url_or_path="https://arxiv.org/abs/2301.12345",
            title="Health Research Paper",
        )
        result = registry.add_source("health", source)

        assert result is True
        domain = registry.get_domain("health")
        assert len(domain.sources) == 1
        assert domain.sources[0].source_id == "src_001"
        assert domain.sources[0].status == SourceStatus.PENDING_APPROVAL.value

    def test_approve_source(self, registry):
        """Test approving source."""
        registry.create_domain("science", "Science", "Science domain")

        source = DomainSource(
            source_id="src_002",
            source_type="pdf_academic",
            url_or_path="/path/to/paper.pdf",
            title="Academic Paper",
        )
        registry.add_source("science", source)

        result = registry.approve_source("science", "src_002", "user_001")

        assert result is True
        domain = registry.get_domain("science")
        approved = [
            s for s in domain.sources if s.status == SourceStatus.APPROVED.value
        ]
        assert len(approved) == 1
        assert approved[0].source_id == "src_002"

    def test_approve_nonexistent_source(self, registry):
        """Test approving non-existent source returns False."""
        registry.create_domain("test", "Test", "Test domain")

        result = registry.approve_source("test", "nonexistent", "user_001")

        assert result is False

    def test_mark_source_ingested(self, registry):
        """Test marking source as ingested."""
        registry.create_domain("biz", "Business", "Business domain")

        source = DomainSource(
            source_id="src_003",
            source_type="web",
            url_or_path="https://example.com/article",
            title="Web Article",
        )
        registry.add_source("biz", source)
        registry.approve_source("biz", "src_003", "user_001")

        result = registry.mark_source_ingested("biz", "src_003", chunks_created=50)

        assert result is True
        domain = registry.get_domain("biz")
        ingested = [
            s for s in domain.sources if s.status == SourceStatus.INGESTED.value
        ]
        assert len(ingested) == 1

    def test_domain_status(self, registry):
        """Test domain status returns correct counts."""
        registry.create_domain("status_test", "Status Test", "Testing status")

        source1 = DomainSource(
            source_id="src_a", source_type="arxiv", url_or_path="url1", title="Title1"
        )
        source2 = DomainSource(
            source_id="src_b", source_type="web", url_or_path="url2", title="Title2"
        )
        source3 = DomainSource(
            source_id="src_c", source_type="pdf", url_or_path="url3", title="Title3"
        )

        registry.add_source("status_test", source1)
        registry.add_source("status_test", source2)
        registry.add_source("status_test", source3)

        registry.approve_source("status_test", "src_a", "user_001")
        registry.approve_source("status_test", "src_b", "user_001")
        registry.mark_source_ingested("status_test", "src_a", chunks_created=100)

        status = registry.get_domain_status("status_test")

        assert status["sources"]["total"] == 3
        assert status["sources"]["pending"] == 1
        assert status["sources"]["approved"] == 1
        assert status["sources"]["ingested"] == 1

    def test_list_domains(self, registry):
        """Test listing all domains."""
        registry.create_domain("domain1", "Domain 1", "First domain")
        registry.create_domain("domain2", "Domain 2", "Second domain")

        domains = registry.list_domains()

        assert len(domains) == 2
        ids = [d.domain_id for d in domains]
        assert "domain1" in ids
        assert "domain2" in ids


class TestPerspectivePipelineIntegration:
    """Tests for PerspectivePipelineIntegration."""

    @pytest.fixture
    def integration(self):
        """Create integration with test config."""
        config = _create_test_config()
        logger = _create_test_logger()
        return PerspectivePipelineIntegration(config, logger)

    def test_initialization_disabled(self, integration):
        """Test integration initializes in disabled state."""
        assert integration.enabled is True  # Config has perspectives enabled
        assert integration.extractor is None

    def test_set_chat_engine(self, integration):
        """Test setting chat engine initializes extractor."""
        mock_engine = MagicMock()
        mock_engine.ask = MagicMock(return_value={"answer": "test"})

        integration.enabled = True
        integration.set_chat_engine(mock_engine)

        assert integration.extractor is not None

    def test_process_chunks_disabled(self, integration):
        """Test processing chunks when disabled returns default metadata."""
        chunks = [
            MagicMock(page_content="Test chunk 1", metadata={}),
            MagicMock(page_content="Test chunk 2", metadata={}),
        ]

        result = integration.process_chunks_sync(chunks, "pdf", "/test/path.pdf")

        assert len(result) == 2
        assert result[0]["perspective_type"] == PerspectiveType.UNCLASSIFIED.value

    def test_calculate_confidence(self, integration):
        """Test confidence calculation."""
        metadata = {
            "perspective_type": "pro",
            "source_type": "arxiv",
            "confidence_extraction": 0.85,
        }

        confidence = integration.calculate_confidence(metadata, vector_similarity=0.80)

        assert 0.0 <= confidence <= 1.0

    def test_get_source_type(self, integration):
        """Test source type detection."""
        assert integration.get_source_type("/path/to/finance.pdf") == "pdf"
        assert integration.get_source_type("https://arxiv.org/abs/1234.5678") == "arxiv"
        assert (
            integration.get_source_type("https://youtube.com/watch?v=abc") == "youtube"
        )


class TestConflictCluster:
    """Tests for ConflictCluster model."""

    def test_create_conflict_cluster(self):
        """Test creating conflict cluster."""
        cluster = ConflictCluster(
            cluster_id="conflict_001",
            topic="Index fund flexibility",
            domain="finance",
            pro_chunks=["chunk_1", "chunk_2"],
            con_chunks=["chunk_3"],
            pro_strength=0.82,
            con_strength=0.75,
            consensus_score=0.35,
        )

        assert cluster.cluster_id == "conflict_001"
        assert cluster.topic == "Index fund flexibility"
        assert len(cluster.pro_chunks) == 2
        assert len(cluster.con_chunks) == 1

    def test_conflict_to_dict(self):
        """Test converting conflict to dictionary."""
        cluster = ConflictCluster(
            cluster_id="conflict_002",
            topic="Active vs Passive",
            domain="finance",
            pro_chunks=["chunk_a"],
            con_chunks=["chunk_b"],
            pro_strength=0.80,
            con_strength=0.78,
            consensus_score=0.40,
        )

        result = cluster.to_dict()

        assert isinstance(result, dict)
        assert result["cluster_id"] == "conflict_002"
        assert result["topic"] == "Active vs Passive"
        assert result["consensus_score"] == 0.40


class TestExtractionResult:
    """Tests for ExtractionResult model."""

    def test_create_extraction_result(self):
        """Test creating extraction result."""
        result = ExtractionResult(
            chunk_id="chunk_001",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.85,
            topics=["index funds", "diversification"],
            key_claims=["Low expense ratios", "Broad market exposure"],
            raw_response="Extracted perspective...",
        )

        assert result.chunk_id == "chunk_001"
        assert result.perspective_type == PerspectiveType.PRO.value
        assert result.confidence == 0.85

    def test_extraction_to_metadata(self):
        """Test converting extraction result to metadata."""
        result = ExtractionResult(
            chunk_id="chunk_002",
            perspective_type=PerspectiveType.CON.value,
            stance=StanceType.CRITICAL.value,
            confidence=0.78,
            topics=["trading limits"],
            key_claims=["Limited flexibility"],
            raw_response="Extracted...",
        )

        metadata = result.to_metadata("arxiv")

        assert isinstance(metadata, PerspectiveMetadata)
        assert metadata.perspective_type == PerspectiveType.CON.value
        assert metadata.source_type == "arxiv"


class TestEndToEnd:
    """End-to-end integration tests."""

    def test_full_domain_lifecycle(self):
        """Test complete domain lifecycle."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = _create_test_config()
            config["perspectives"]["domains"]["domains_dir"] = tmpdir
            logger = _create_test_logger()
            registry = DomainRegistry(config, logger)

            domain = registry.create_domain(
                "e2e_test",
                "E2E Test Domain",
                "Testing full lifecycle",
            )

            assert domain.status == DomainStatus.REQUESTED.value

            source = DomainSource(
                source_id="e2e_src_1",
                source_type="arxiv",
                url_or_path="https://arxiv.org/abs/2301.00001",
                title="Test Paper",
            )
            registry.add_source("e2e_test", source)

            domain = registry.get_domain("e2e_test")
            assert len(domain.sources) == 1

            registry.approve_source("e2e_test", "e2e_src_1", "test_user")

            domain = registry.get_domain("e2e_test")
            approved = [
                s for s in domain.sources if s.status == SourceStatus.APPROVED.value
            ]
            assert len(approved) == 1

            registry.mark_source_ingested("e2e_test", "e2e_src_1", chunks_created=100)

            status = registry.get_domain_status("e2e_test")
            assert status["sources"]["ingested"] == 1
            assert status["total_chunks"] == 100

    def test_confidence_calculation_chain(self):
        """Test confidence calculation through multiple scenarios."""
        config = _create_test_config()
        logger = _create_test_logger()
        calculator = ConfidenceCalculator(config, logger)

        scenarios = [
            {"vector": 0.9, "source": "arxiv", "extraction": 0.9, "clarity": 0.9},
            {"vector": 0.5, "source": "web", "extraction": 0.5, "clarity": 0.5},
            {
                "vector": 0.3,
                "source": "youtube_general",
                "extraction": 0.3,
                "clarity": 0.3,
            },
        ]

        for scenario in scenarios:
            confidence = calculator.calculate(
                vector_similarity=scenario["vector"],
                source_type=scenario["source"],
                extraction_quality=scenario["extraction"],
                perspective_clarity=scenario["clarity"],
            )

            assert 0.0 <= confidence <= 1.0
            assert isinstance(confidence, float)

    def test_perspective_metadata_roundtrip(self):
        """Test PerspectiveMetadata serialization roundtrip."""
        original = PerspectiveMetadata(
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence_extraction=0.88,
            domain_tags=["finance", "investing"],
            topics=["portfolio theory"],
            chunk_id="roundtrip_001",
            source_type="pdf_academic",
        )

        data = original.to_dict()
        restored = PerspectiveMetadata.from_dict(data)

        assert restored.perspective_type == original.perspective_type
        assert restored.stance == original.stance
        assert restored.confidence_extraction == original.confidence_extraction
        assert restored.chunk_id == original.chunk_id


def _create_test_config() -> Dict[str, Any]:
    """Create test configuration."""
    return {
        "features": {
            "perspectives_enabled": True,
        },
        "perspectives": {
            "enabled": True,
            "extraction_batch_size": 10,
            "confidence_threshold": 0.6,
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
            },
            "domains": {
                "domains_dir": "data/domains",
                "auto_fetch_enabled": True,
                "approval_required": True,
            },
        },
    }


def _create_test_logger():
    """Create test logger."""
    import logging

    logger = logging.getLogger("test_perspective_integration")
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(logging.DEBUG)
        logger.addHandler(handler)
    return logger


class TestPrompts:
    """Tests for prompt building functions."""

    def test_build_classification_prompt(self):
        """Test single classification prompt building."""
        from src.perspective.prompts import build_classification_prompt

        prompt = build_classification_prompt(
            "This is a test text about finance", domain_context="finance"
        )

        assert "This is a test text about finance" in prompt
        assert "finance" in prompt
        assert "pro" in prompt.lower()
        assert "con" in prompt.lower()

    def test_build_classification_prompt_no_domain(self):
        """Test classification prompt without domain."""
        from src.perspective.prompts import build_classification_prompt

        prompt = build_classification_prompt("Simple text")

        assert "Simple text" in prompt
        assert "General" in prompt

    def test_build_batch_prompt(self):
        """Test batch classification prompt building."""
        from src.perspective.prompts import build_batch_prompt

        chunks = ["First chunk", "Second chunk", "Third chunk"]
        prompt = build_batch_prompt(chunks, domain_context="tech")

        assert "First chunk" in prompt
        assert "Second chunk" in prompt
        assert "[0]" in prompt
        assert "[1]" in prompt
        assert "tech" in prompt

    def test_build_batch_prompt_no_domain(self):
        """Test batch prompt without domain."""
        from src.perspective.prompts import build_batch_prompt

        chunks = ["Chunk one"]
        prompt = build_batch_prompt(chunks)

        assert "Chunk one" in prompt

    def test_build_conflict_prompt(self):
        """Test conflict verification prompt building."""
        from src.perspective.prompts import build_conflict_prompt

        prompt = build_conflict_prompt(
            "Statement A says X is true", "Statement B says X is false"
        )

        assert "Statement A says X is true" in prompt
        assert "Statement B says X is false" in prompt
        assert "CONTRADICTION" in prompt

    def test_build_domain_extraction_prompt(self):
        """Test domain extraction prompt building."""
        from src.perspective.prompts import build_domain_extraction_prompt

        prompt = build_domain_extraction_prompt("Text about machine learning")

        assert "Text about machine learning" in prompt
        assert "domains" in prompt.lower()
        assert "topics" in prompt.lower()

    def test_prompt_templates(self):
        """Test prompt templates dictionary."""
        from src.perspective.prompts import PROMPT_TEMPLATES

        assert "classification" in PROMPT_TEMPLATES
        assert "batch" in PROMPT_TEMPLATES
        assert "conflict" in PROMPT_TEMPLATES
        assert "domain" in PROMPT_TEMPLATES
        assert len(PROMPT_TEMPLATES) == 4


class TestDomainConfig:
    """Tests for DomainConfig model."""

    def test_create_new_domain_config(self):
        """Test creating new domain config."""
        config = DomainConfig.create_new(
            "test_domain", "Test Domain", "A test domain description"
        )

        assert config.domain_id == "test_domain"
        assert config.name == "Test Domain"
        assert config.description == "A test domain description"
        assert config.status == DomainStatus.REQUESTED.value

    def test_domain_config_to_dict(self):
        """Test domain config serialization."""
        config = DomainConfig.create_new("dict_test", "Dict Test")
        data = config.to_dict()

        assert isinstance(data, dict)
        assert data["domain_id"] == "dict_test"
        assert data["name"] == "Dict Test"

    def test_domain_config_from_dict(self):
        """Test domain config deserialization."""
        data = {
            "domain_id": "from_dict",
            "name": "From Dict",
            "description": "Test",
            "status": "requested",
            "total_chunks": 0,
            "sources": [],
            "tags": [],
            "dependencies": [],
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }

        config = DomainConfig.from_dict(data)

        assert config.domain_id == "from_dict"
        assert config.name == "From Dict"


class TestSourceAuthority:
    """Tests for SourceAuthority model."""

    def test_score_arxiv(self):
        """Test arxiv authority score."""
        score = SourceAuthority.score("arxiv")
        assert score == 0.90

    def test_score_youtube(self):
        """Test youtube authority score."""
        score = SourceAuthority.score("youtube")
        assert 0.4 <= score <= 0.7

    def test_score_youtube_verified(self):
        """Test youtube verified authority score."""
        score = SourceAuthority.score("youtube_verified")
        assert 0.5 <= score <= 0.8

    def test_score_pdf(self):
        """Test pdf authority score."""
        score = SourceAuthority.score("pdf")
        assert score == 0.70

    def test_score_pdf_academic(self):
        """Test pdf academic authority score."""
        score = SourceAuthority.score("pdf_academic")
        assert score == 0.80

    def test_score_web(self):
        """Test web authority score."""
        score = SourceAuthority.score("web")
        assert score == 0.50

    def test_score_unknown(self):
        """Test unknown source authority score."""
        score = SourceAuthority.score("unknown_type")
        assert score == 0.50

    def test_score_with_multiplier(self):
        """Test score with multiplier applied."""
        score = SourceAuthority.score("arxiv", citation_count=150)
        assert score > 0.90

    def test_score_with_academic_publisher(self):
        """Test score with academic publisher multiplier."""
        score = SourceAuthority.score("pdf", publisher_type="academic")
        assert score > 0.70


class TestPerspectiveType:
    """Tests for PerspectiveType enum."""

    def test_perspective_types(self):
        """Test all perspective types exist."""
        assert PerspectiveType.PRO.value == "pro"
        assert PerspectiveType.CON.value == "con"
        assert PerspectiveType.NEUTRAL.value == "neutral"
        assert PerspectiveType.VIEWPOINT_A.value == "viewpoint_a"
        assert PerspectiveType.VIEWPOINT_B.value == "viewpoint_b"
        assert PerspectiveType.UNCLASSIFIED.value == "unclassified"


class TestStanceType:
    """Tests for StanceType enum."""

    def test_stance_types(self):
        """Test all stance types exist."""
        assert StanceType.SUPPORTIVE.value == "supportive"
        assert StanceType.CRITICAL.value == "critical"
        assert StanceType.SKEPTICAL.value == "skeptical"
        assert StanceType.NEUTRAL.value == "neutral"


class TestSourceType:
    """Tests for SourceType enum."""

    def test_source_types(self):
        """Test all source types exist."""
        assert SourceType.ARXIV.value == "arxiv"
        assert SourceType.YOUTUBE.value == "youtube"
        assert SourceType.YOUTUBE_VERIFIED.value == "youtube_verified"
        assert SourceType.PDF.value == "pdf"
        assert SourceType.PDF_ACADEMIC.value == "pdf_academic"
        assert SourceType.WEB.value == "web"
        assert SourceType.CODE.value == "code"
        assert SourceType.AUDIO.value == "audio"
        assert SourceType.VIDEO.value == "video"
        assert SourceType.UNKNOWN.value == "unknown"


class TestMultiPerspectiveResponse:
    """Tests for MultiPerspectiveResponse model."""

    def test_create_response(self):
        """Test creating multi-perspective response."""
        response = MultiPerspectiveResponse(
            question="Test question?",
            synthesis="Test synthesis",
            perspectives={"pro": [], "con": []},
            conflicts=[],
            confidences={"pro": 0.8, "con": 0.7},
        )

        assert response.question == "Test question?"
        assert response.synthesis == "Test synthesis"

    def test_has_conflicts_true(self):
        """Test has_conflicts returns True when conflicts exist."""
        response = MultiPerspectiveResponse(
            question="Test?",
            synthesis="Test",
            perspectives={},
            conflicts=[{"topic": "test"}],
            confidences={},
        )

        assert response.has_conflicts() is True

    def test_has_conflicts_false(self):
        """Test has_conflicts returns False when no conflicts."""
        response = MultiPerspectiveResponse(
            question="Test?",
            synthesis="Test",
            perspectives={},
            conflicts=[],
            confidences={},
        )

        assert response.has_conflicts() is False

    def test_get_dominant_perspective(self):
        """Test getting dominant perspective."""
        response = MultiPerspectiveResponse(
            question="Test?",
            synthesis="Test",
            perspectives={},
            conflicts=[],
            confidences={"pro": 0.8, "con": 0.6, "neutral": 0.5},
        )

        assert response.get_dominant_perspective() == "pro"

    def test_get_dominant_perspective_empty(self):
        """Test getting dominant with empty confidences."""
        response = MultiPerspectiveResponse(
            question="Test?",
            synthesis="Test",
            perspectives={},
            conflicts=[],
            confidences={},
        )

        assert response.get_dominant_perspective() == "neutral"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
