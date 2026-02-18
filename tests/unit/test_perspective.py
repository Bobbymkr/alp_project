"""
Unit Tests for Multi-Perspective Intelligence System

Tests cover:
- Data models (models.py)
- Confidence calculator (confidence.py)
- Perspective extraction (extractor.py)
- Conflict detection (conflict.py)
- Domain registry (domain.py)
"""

import pytest
from datetime import datetime
from typing import Dict, Any

from src.perspective.models import (
    PerspectiveMetadata,
    SourceAuthority,
    ConflictCluster,
    DomainConfig,
    DomainSource,
    PerspectiveType,
    StanceType,
    SourceType,
    DomainStatus,
    SourceStatus,
    ExtractionResult,
    MultiPerspectiveResponse,
)
from src.perspective.confidence import (
    ConfidenceCalculator,
    ConfidenceWeights,
    ConfidenceBreakdown,
)


class TestPerspectiveMetadata:
    """Tests for PerspectiveMetadata dataclass."""

    def test_create_metadata(self):
        """Test creating perspective metadata."""
        metadata = PerspectiveMetadata(
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence_extraction=0.85,
            domain_tags=["finance", "investing"],
            topics=["index funds", "passive investing"],
            chunk_id="test_chunk_001",
            source_type="arxiv",
        )

        assert metadata.perspective_type == "pro"
        assert metadata.stance == "supportive"
        assert metadata.confidence_extraction == 0.85
        assert "finance" in metadata.domain_tags
        assert metadata.version == "1.0"

    def test_to_dict(self):
        """Test converting metadata to dictionary."""
        metadata = PerspectiveMetadata(
            perspective_type=PerspectiveType.CON.value,
            stance=StanceType.CRITICAL.value,
            confidence_extraction=0.90,
            domain_tags=["technology"],
            chunk_id="chunk_002",
        )

        result = metadata.to_dict()

        assert isinstance(result, dict)
        assert result["perspective_type"] == "con"
        assert result["stance"] == "critical"
        assert result["confidence_extraction"] == 0.90
        assert result["domain_tags"] == "technology"

    def test_from_dict(self):
        """Test creating metadata from dictionary."""
        data = {
            "perspective_type": "neutral",
            "stance": "neutral",
            "confidence_extraction": 0.75,
            "domain_tags": "economics,policy",
            "topics": "monetary policy",
            "chunk_id": "chunk_003",
        }

        metadata = PerspectiveMetadata.from_dict(data)

        assert metadata.perspective_type == "neutral"
        assert metadata.stance == "neutral"
        assert metadata.confidence_extraction == 0.75
        assert "economics" in metadata.domain_tags
        assert "policy" in metadata.domain_tags

    def test_unclassified_metadata(self):
        """Test creating unclassified default metadata."""
        metadata = PerspectiveMetadata.unclassified("chunk_004")

        assert metadata.perspective_type == PerspectiveType.UNCLASSIFIED.value
        assert metadata.stance == StanceType.NEUTRAL.value
        assert metadata.confidence_extraction == 0.0
        assert metadata.chunk_id == "chunk_004"


class TestSourceAuthority:
    """Tests for SourceAuthority scoring."""

    def test_arxiv_score(self):
        """Test arXiv source scoring."""
        score = SourceAuthority.score("arxiv")
        assert score == 0.90

        score_with_citations = SourceAuthority.score("arxiv", citation_count=150)
        assert score_with_citations > 0.90

    def test_youtube_score(self):
        """Test YouTube source scoring."""
        general_score = SourceAuthority.score("youtube")
        assert general_score == 0.48

        verified_score = SourceAuthority.score(
            "youtube", is_verified=True, is_educational=True
        )
        assert verified_score > general_score
        assert verified_score == 0.78

    def test_pdf_score(self):
        """Test PDF source scoring."""
        general_score = SourceAuthority.score("pdf")
        assert general_score == 0.70

        academic_score = SourceAuthority.score("pdf", publisher_type="academic")
        assert academic_score > general_score

    def test_detect_source_type_arxiv(self):
        """Test detecting arXiv source type."""
        assert (
            SourceAuthority.detect_source_type("https://arxiv.org/abs/2301.12345")
            == SourceType.ARXIV.value
        )

    def test_detect_source_type_youtube(self):
        """Test detecting YouTube source type."""
        assert (
            SourceAuthority.detect_source_type("https://youtube.com/watch?v=test")
            == SourceType.YOUTUBE.value
        )

        assert (
            SourceAuthority.detect_source_type("https://youtu.be/test")
            == SourceType.YOUTUBE.value
        )

    def test_detect_source_type_pdf(self):
        """Test detecting PDF source type."""
        assert (
            SourceAuthority.detect_source_type("/path/to/document.pdf")
            == SourceType.PDF.value
        )

    def test_detect_source_type_audio(self):
        """Test detecting audio source type."""
        assert (
            SourceAuthority.detect_source_type("/path/to/audio.mp3")
            == SourceType.AUDIO.value
        )

        assert (
            SourceAuthority.detect_source_type("/path/to/podcast.wav")
            == SourceType.AUDIO.value
        )

    def test_detect_source_type_video(self):
        """Test detecting video source type."""
        assert (
            SourceAuthority.detect_source_type("/path/to/video.mp4")
            == SourceType.VIDEO.value
        )
        assert (
            SourceAuthority.detect_source_type("/path/to/movie.avi")
            == SourceType.VIDEO.value
        )

    def test_detect_source_type_code(self):
        """Test detecting code source type."""
        assert (
            SourceAuthority.detect_source_type("/path/to/script.py")
            == SourceType.CODE.value
        )
        assert (
            SourceAuthority.detect_source_type("/path/to/app.js")
            == SourceType.CODE.value
        )

    def test_detect_source_type_with_metadata(self):
        """Test source type detection with metadata override."""
        assert (
            SourceAuthority.detect_source_type(
                "/path/to/file.pdf", metadata={"source_type": "arxiv"}
            )
            == SourceType.ARXIV.value
        )

    def test_detect_source_type_youtube_verified(self):
        """Test detecting verified YouTube source."""
        assert (
            SourceAuthority.detect_source_type(
                "https://youtube.com/watch?v=test", metadata={"channel_verified": True}
            )
            == SourceType.YOUTUBE_VERIFIED.value
        )

    def test_detect_source_type_pdf_academic(self):
        """Test detecting academic PDF source."""
        assert (
            SourceAuthority.detect_source_type(
                "/path/to/paper.pdf", metadata={"publisher_type": "academic"}
            )
            == SourceType.PDF_ACADEMIC.value
        )

    def test_detect_source_type_unknown(self):
        """Test detecting unknown source type."""
        assert (
            SourceAuthority.detect_source_type("/path/to/file.xyz")
            == SourceType.UNKNOWN.value
        )

    def test_calculate_authority_with_youtube_verified_educational(self):
        """Test authority with verified educational YouTube."""
        authority = SourceAuthority.score(
            source_type=SourceType.YOUTUBE_VERIFIED.value,
            is_verified=True,
            is_educational=True,
        )

        assert authority > 0.75

    def test_calculate_authority_with_youtube_unverified(self):
        """Test authority with unverified YouTube."""
        authority = SourceAuthority.score(
            source_type=SourceType.YOUTUBE.value,
            is_verified=False,
        )

        assert authority < 0.65

    def test_calculate_authority_youtube_verified_expert(self):
        """Test authority with verified but non-educational YouTube."""
        authority = SourceAuthority.score(
            source_type=SourceType.YOUTUBE_VERIFIED.value,
            is_verified=True,
            is_educational=False,
        )

        assert authority >= 0.8

    def test_calculate_authority_with_pdf_self_published(self):
        """Test authority with self-published PDF."""
        authority = SourceAuthority.score(
            source_type=SourceType.PDF.value,
            publisher_type="self_published",
        )

        assert authority < 0.6

    def test_calculate_authority_with_arxiv_cited(self):
        """Test authority with highly cited arxiv."""
        authority = SourceAuthority.score(
            source_type=SourceType.ARXIV.value,
            citation_count=100,
        )

        assert authority > 0.9

    def test_calculate_authority_arxiv_top_tier_publisher(self):
        """Test authority with top tier publisher."""
        authority = SourceAuthority.score(
            source_type=SourceType.ARXIV.value,
            citation_count=100,
            publisher_type="top_tier",
        )

        assert authority > 0.95

    def test_calculate_authority_pdf_academic_publisher(self):
        """Test authority with academic PDF publisher."""
        authority = SourceAuthority.score(
            source_type=SourceType.PDF.value,
            publisher_type="academic",
        )

        assert authority > 0.7

    def test_conflict_cluster_calculate_consensus_zero_strengths(self):
        """Test consensus with zero strengths."""
        cluster = ConflictCluster(
            cluster_id="zero_test",
            topic="Test",
            domain="test",
            pro_chunks=["p1"],
            con_chunks=["c1"],
            pro_strength=0.0,
            con_strength=0.0,
        )

        consensus = cluster.calculate_consensus()

        assert consensus == 1.0


class TestDomainConfig:
    """Tests for ConflictCluster."""

    def test_create_cluster(self):
        """Test creating a conflict cluster."""
        cluster = ConflictCluster(
            cluster_id="conflict_001",
            topic="Cryptocurrency investment",
            domain="finance",
            pro_chunks=["chunk_001", "chunk_002"],
            con_chunks=["chunk_003"],
            pro_strength=0.75,
            con_strength=0.65,
        )

        assert cluster.cluster_id == "conflict_001"
        assert len(cluster.pro_chunks) == 2
        assert len(cluster.con_chunks) == 1

    def test_calculate_consensus(self):
        """Test consensus score calculation."""
        cluster = ConflictCluster(
            cluster_id="conflict_002",
            topic="AI regulation",
            domain="technology",
            pro_chunks=["c1"],
            con_chunks=["c2"],
            pro_strength=0.8,
            con_strength=0.8,
        )

        consensus = cluster.calculate_consensus()

        assert 0.0 <= consensus <= 1.0
        assert consensus == 1.0

    def test_consensus_with_imbalance(self):
        """Test consensus with unequal strengths."""
        cluster = ConflictCluster(
            cluster_id="conflict_003",
            topic="Remote work",
            domain="business",
            pro_chunks=["c1"],
            con_chunks=["c2"],
            pro_strength=0.9,
            con_strength=0.3,
        )

        consensus = cluster.calculate_consensus()

        assert consensus < 1.0

    def test_to_dict_and_from_dict(self):
        """Test serialization round-trip."""
        original = ConflictCluster(
            cluster_id="conflict_004",
            topic="Test topic",
            domain="test",
            pro_chunks=["p1", "p2"],
            con_chunks=["c1"],
            pro_strength=0.8,
            con_strength=0.6,
        )

        data = original.to_dict()
        restored = ConflictCluster.from_dict(data)

        assert restored.cluster_id == original.cluster_id
        assert restored.topic == original.topic
        assert restored.pro_chunks == original.pro_chunks
        assert restored.con_strength == original.con_strength

    def test_conflict_cluster_to_dict_covers_all_fields(self):
        """Test ConflictCluster.to_dict covers all fields."""
        cluster = ConflictCluster(
            cluster_id="test_cluster",
            topic="Test topic",
            domain="test_domain",
            pro_chunks=["p1"],
            con_chunks=["c1"],
            neutral_chunks=["n1"],
            pro_strength=0.8,
            con_strength=0.6,
            consensus_score=0.7,
        )

        data = cluster.to_dict()

        assert data["cluster_id"] == "test_cluster"
        assert data["topic"] == "Test topic"
        assert data["domain"] == "test_domain"
        assert data["pro_chunks"] == ["p1"]
        assert data["con_chunks"] == ["c1"]
        assert data["neutral_chunks"] == ["n1"]
        assert data["pro_strength"] == 0.8
        assert data["con_strength"] == 0.6
        assert data["consensus_score"] == 0.7

    def test_conflict_cluster_from_dict_covers_all_fields(self):
        """Test ConflictCluster.from_dict with all fields."""
        data = {
            "cluster_id": "test_cluster",
            "topic": "Test topic",
            "domain": "test_domain",
            "pro_chunks": ["p1"],
            "con_chunks": ["c1"],
            "neutral_chunks": ["n1"],
            "pro_strength": 0.8,
            "con_strength": 0.6,
            "consensus_score": 0.7,
            "created_at": "2024-01-01",
            "last_updated": "2024-01-02",
            "access_count": 5,
        }

        cluster = ConflictCluster.from_dict(data)

        assert cluster.cluster_id == "test_cluster"
        assert cluster.topic == "Test topic"
        assert cluster.domain == "test_domain"
        assert cluster.pro_chunks == ["p1"]
        assert cluster.con_chunks == ["c1"]
        assert cluster.neutral_chunks == ["n1"]
        assert cluster.pro_strength == 0.8
        assert cluster.con_strength == 0.6
        assert cluster.consensus_score == 0.7
        assert cluster.created_at == "2024-01-01"
        assert cluster.last_updated == "2024-01-02"
        assert cluster.access_count == 5


class TestDomainConfig:
    """Tests for DomainConfig."""

    def test_create_domain(self):
        """Test creating a domain configuration."""
        domain = DomainConfig.create_new(
            "finance",
            "Finance & Investing",
            "Personal finance and investment strategies",
        )

        assert domain.domain_id == "finance"
        assert domain.name == "Finance & Investing"
        assert domain.status == DomainStatus.REQUESTED.value

    def test_domain_with_sources(self):
        """Test domain with sources."""
        source = DomainSource(
            source_id="src_001",
            source_type="arxiv",
            url_or_path="https://arxiv.org/abs/2301.12345",
            title="Test Paper",
            author_or_channel="Test Author",
            status=SourceStatus.APPROVED.value,
        )

        domain = DomainConfig(
            domain_id="test",
            name="Test Domain",
            sources=[source],
        )

        assert len(domain.sources) == 1
        assert domain.sources[0].source_id == "src_001"

    def test_to_dict_and_from_dict(self):
        """Test domain serialization."""
        original = DomainConfig(
            domain_id="ml",
            name="Machine Learning",
            description="ML concepts",
            status=DomainStatus.ACTIVE.value,
            total_chunks=100,
            perspectives_count={"pro": 40, "con": 30, "neutral": 30},
        )

        data = original.to_dict()
        restored = DomainConfig.from_dict(data)

        assert restored.domain_id == original.domain_id
        assert restored.total_chunks == original.total_chunks
        assert restored.perspectives_count == original.perspectives_count

    def test_domain_source_from_dict_minimal(self):
        """Test DomainSource.from_dict with minimal data."""
        source = DomainSource.from_dict({})

        assert source.source_id == ""
        assert source.source_type == "unknown"
        assert source.url_or_path == ""
        assert source.title == "Unknown"
        assert source.author_or_channel == "Unknown"
        assert source.quality_score == 0.5
        assert source.status == SourceStatus.PENDING_APPROVAL.value


class TestExtractionResult:
    """Tests for ExtractionResult."""

    def test_create_result(self):
        """Test creating an extraction result."""
        result = ExtractionResult(
            chunk_id="chunk_001",
            perspective_type=PerspectiveType.PRO.value,
            stance=StanceType.SUPPORTIVE.value,
            confidence=0.85,
            domain_tags=["finance"],
            topics=["investing"],
            key_claims=["Index funds are low cost"],
        )

        assert result.chunk_id == "chunk_001"
        assert result.perspective_type == "pro"
        assert result.confidence == 0.85

    def test_to_metadata(self):
        """Test converting result to metadata."""
        result = ExtractionResult(
            chunk_id="chunk_002",
            perspective_type=PerspectiveType.CON.value,
            stance=StanceType.CRITICAL.value,
            confidence=0.90,
            domain_tags=["crypto"],
        )

        metadata = result.to_metadata("arxiv")

        assert isinstance(metadata, PerspectiveMetadata)
        assert metadata.perspective_type == "con"
        assert metadata.source_type == "arxiv"


class TestMultiPerspectiveResponse:
    """Tests for MultiPerspectiveResponse."""

    def test_create_response(self):
        """Test creating a multi-perspective response."""
        conflict = ConflictCluster(
            cluster_id="test_conflict",
            topic="Investing",
            domain="finance",
            pro_chunks=["c1"],
            con_chunks=["c2"],
        )

        response = MultiPerspectiveResponse(
            question="Should I invest in index funds?",
            synthesis="Index funds offer diversification at low cost...",
            perspectives={
                "pro": [{"content": "Low cost", "source": "doc1.pdf"}],
                "con": [{"content": "Limited upside", "source": "doc2.pdf"}],
            },
            conflicts=[conflict],
            confidences={"pro": 0.85, "con": 0.70},
        )

        assert response.question == "Should I invest in index funds?"
        assert response.has_conflicts() is True
        assert response.get_dominant_perspective() == "pro"

    def test_no_conflicts(self):
        """Test response without conflicts."""
        response = MultiPerspectiveResponse(
            question="What is an index fund?",
            synthesis="An index fund is a type of mutual fund...",
            perspectives={"neutral": [{"content": "Definition"}]},
            confidences={"neutral": 0.90},
        )

        assert response.has_conflicts() is False
        assert response.get_dominant_perspective() == "neutral"

    def test_to_dict(self):
        """Test response serialization."""
        response = MultiPerspectiveResponse(
            question="Test?",
            synthesis="Test synthesis",
        )

        data = response.to_dict()

        assert "question" in data
        assert "synthesis" in data
        assert "has_conflicts" in data


class TestConfidenceWeights:
    """Tests for ConfidenceWeights."""

    def test_default_weights(self):
        """Test default weight values."""
        weights = ConfidenceWeights()

        assert weights.vector_similarity == 0.25
        assert weights.source_authority == 0.30
        assert weights.extraction_quality == 0.25
        assert weights.perspective_clarity == 0.20

    def test_weights_sum_to_one(self):
        """Test that weights sum to 1.0."""
        weights = ConfidenceWeights()

        total = (
            weights.vector_similarity
            + weights.source_authority
            + weights.extraction_quality
            + weights.perspective_clarity
        )

        assert abs(total - 1.0) < 0.001

    def test_custom_weights(self):
        """Test custom weight values."""
        weights = ConfidenceWeights(
            vector_similarity=0.3,
            source_authority=0.3,
            extraction_quality=0.2,
            perspective_clarity=0.2,
        )

        assert weights.vector_similarity == 0.3

    def test_invalid_weights(self):
        """Test that invalid weights raise error."""
        with pytest.raises(ValueError):
            ConfidenceWeights(
                vector_similarity=0.5,
                source_authority=0.5,
                extraction_quality=0.5,
                perspective_clarity=0.5,
            )


class TestConfidenceCalculator:
    """Tests for ConfidenceCalculator."""

    def test_calculate_basic(self):
        """Test basic confidence calculation."""
        calculator = ConfidenceCalculator()

        confidence = calculator.calculate(
            vector_similarity=0.8,
            source_type="arxiv",
            extraction_quality=0.9,
            perspective_clarity=0.85,
        )

        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.7

    def test_calculate_with_low_values(self):
        """Test calculation with low component values."""
        calculator = ConfidenceCalculator()

        confidence = calculator.calculate(
            vector_similarity=0.3,
            source_type="web",
            extraction_quality=0.4,
            perspective_clarity=0.5,
        )

        assert confidence < 0.6

    def test_calculate_breakdown(self):
        """Test detailed breakdown calculation."""
        calculator = ConfidenceCalculator()

        breakdown = calculator.calculate_breakdown(
            vector_similarity=0.9,
            source_type="arxiv",
            extraction_quality=0.85,
            perspective_clarity=0.9,
        )

        assert isinstance(breakdown, ConfidenceBreakdown)
        assert breakdown.vector_similarity == 0.9
        assert breakdown.source_authority == 0.90
        assert breakdown.final_score > 0.8

    def test_classify_confidence(self):
        """Test confidence classification."""
        calculator = ConfidenceCalculator()

        assert calculator.classify_confidence(0.9) == "high"
        assert calculator.classify_confidence(0.7) == "medium"
        assert calculator.classify_confidence(0.3) == "low"

    def test_perspective_strength(self):
        """Test aggregate perspective strength calculation."""
        calculator = ConfidenceCalculator()

        chunks = [
            {
                "metadata": {
                    "perspective_type": "pro",
                    "source_type": "arxiv",
                    "confidence_extraction": 0.9,
                },
                "similarity": 0.85,
            },
            {
                "metadata": {
                    "perspective_type": "pro",
                    "source_type": "pdf",
                    "confidence_extraction": 0.8,
                },
                "similarity": 0.75,
            },
            {
                "metadata": {
                    "perspective_type": "con",
                    "source_type": "web",
                    "confidence_extraction": 0.6,
                },
                "similarity": 0.6,
            },
        ]

        strengths = calculator.calculate_perspective_strength(chunks)

        assert "pro" in strengths
        assert "con" in strengths
        assert strengths["pro"] > strengths["con"]

    def test_perspective_strength_empty_scores(self):
        """Test perspective strength with empty scores list."""
        calculator = ConfidenceCalculator()

        chunks = [
            {
                "metadata": {
                    "perspective_type": "pro",
                    "source_type": "arxiv",
                    "confidence_extraction": 0.9,
                },
                "similarity": 0.85,
            },
            {
                "metadata": {
                    "perspective_type": "con",
                    "source_type": "arxiv",
                    "confidence_extraction": 0.0,
                },
                "similarity": 0.0,
            },
        ]

        strengths = calculator.calculate_perspective_strength(chunks)

        assert strengths["pro"] > 0
        assert "con" in strengths

    def test_custom_config(self):
        """Test calculator with custom configuration."""
        config = {
            "perspectives": {
                "confidence": {
                    "weight_vector_similarity": 0.3,
                    "weight_source_authority": 0.3,
                    "weight_extraction_quality": 0.2,
                    "weight_perspective_clarity": 0.2,
                }
            }
        }

        calculator = ConfidenceCalculator(config)

        assert calculator.weights.vector_similarity == 0.3

    def test_get_quality_threshold(self):
        """Test threshold values."""
        calculator = ConfidenceCalculator()

        assert calculator.get_quality_threshold("low") == 0.4
        assert calculator.get_quality_threshold("medium") == 0.6
        assert calculator.get_quality_threshold("high") == 0.8
        assert calculator.get_quality_threshold("invalid") == 0.6

    def test_calculate_with_unknown_source_type(self):
        """Test calculation with unknown source type uses default."""
        calculator = ConfidenceCalculator()

        confidence = calculator.calculate(
            vector_similarity=0.8,
            source_type="unknown_type",
            extraction_quality=None,
            perspective_clarity=0.8,
        )

        assert 0.0 <= confidence <= 1.0

    def test_calculate_breakdown_with_none_extraction_quality(self):
        """Test breakdown calculation with None extraction quality."""
        calculator = ConfidenceCalculator()

        breakdown = calculator.calculate_breakdown(
            vector_similarity=0.9,
            source_type="unknown_type",
            extraction_quality=None,
            perspective_clarity=0.9,
        )

        assert breakdown.extraction_quality == 0.5

    def test_confidence_breakdown_to_dict(self):
        """Test ConfidenceBreakdown serialization."""
        calculator = ConfidenceCalculator()

        breakdown = calculator.calculate_breakdown(
            vector_similarity=0.9,
            source_type="arxiv",
            extraction_quality=0.85,
            perspective_clarity=0.9,
        )

        data = breakdown.to_dict()

        assert "components" in data
        assert "weights" in data
        assert "final_score" in data
        assert data["components"]["vector_similarity"] == 0.9


class TestFactoryFunctions:
    """Tests for factory functions."""

    def test_create_confidence_calculator(self):
        """Test confidence calculator factory."""
        from src.perspective.confidence import create_confidence_calculator

        calculator = create_confidence_calculator()

        assert calculator is not None

    def test_create_confidence_calculator_with_config(self):
        """Test confidence calculator factory with config."""
        from src.perspective.confidence import create_confidence_calculator

        config = {
            "perspectives": {
                "confidence": {
                    "weight_vector_similarity": 0.3,
                    "weight_source_authority": 0.3,
                    "weight_extraction_quality": 0.2,
                    "weight_perspective_clarity": 0.2,
                }
            }
        }
        calculator = create_confidence_calculator(config)

        assert calculator.weights.vector_similarity == 0.3

    def test_create_conflict_detector(self):
        """Test conflict detector factory."""
        from src.perspective.conflict import create_conflict_detector
        from tests.fixtures.perspective_fixtures import (
            create_test_config,
            create_test_logger,
            MockEmbedder,
            MockChatEngine,
        )

        config = create_test_config()
        logger = create_test_logger()
        detector = create_conflict_detector(
            MockEmbedder(), MockChatEngine(), config, logger
        )

        assert detector is not None

    def test_create_domain_registry(self):
        """Test domain registry factory."""
        from src.perspective.domain import create_domain_registry
        from tests.fixtures.perspective_fixtures import (
            create_test_config,
            create_test_logger,
        )

        config = create_test_config()
        logger = create_test_logger()
        registry = create_domain_registry(config, logger)

        assert registry is not None

    def test_create_perspective_integration(self):
        """Test perspective integration factory."""
        from src.perspective.integration import create_perspective_integration
        from tests.fixtures.perspective_fixtures import (
            create_test_config,
            create_test_logger,
        )

        config = create_test_config()
        logger = create_test_logger()
        integration = create_perspective_integration(config, logger)

        assert integration is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
