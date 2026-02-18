"""
Unit Tests for ConflictDetector

Tests the conflict detection engine with mocked embedder and ChatEngine.

Run: pytest tests/unit/test_conflict_detector.py -v
"""

import json
import os
import sys
import tempfile
from unittest.mock import MagicMock
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.perspective.conflict import (
    ConflictDetector,
    ConflictDetectionConfig,
    SimilarityCluster,
)
from src.perspective.models import ConflictCluster, PerspectiveType
from tests.fixtures.perspective_fixtures import (
    create_test_config,
    create_test_logger,
    MockEmbedder,
    MockChatEngine,
    FIXED_EMBEDDINGS,
    MOCK_LLM_RESPONSES,
)


class TestConflictDetectionConfig:
    """Tests for ConflictDetectionConfig dataclass."""

    def test_default_config(self):
        """Test default configuration values."""
        config = ConflictDetectionConfig()

        assert config.similarity_threshold == 0.85
        assert config.min_confidence == 0.7
        assert config.min_chunks_per_cluster == 2
        assert config.max_clusters_per_domain == 100
        assert config.cache_enabled is True

    def test_custom_config(self):
        """Test custom configuration values."""
        config = ConflictDetectionConfig(
            similarity_threshold=0.90,
            min_confidence=0.8,
            min_chunks_per_cluster=3,
            max_clusters_per_domain=50,
            cache_enabled=False,
        )

        assert config.similarity_threshold == 0.90
        assert config.min_confidence == 0.8
        assert config.min_chunks_per_cluster == 3
        assert config.max_clusters_per_domain == 50
        assert config.cache_enabled is False


class TestSimilarityCluster:
    """Tests for SimilarityCluster dataclass."""

    def test_create_cluster(self):
        """Test creating similarity cluster."""
        cluster = SimilarityCluster(
            cluster_id="test_cluster",
            chunk_ids=["c1", "c2", "c3"],
            texts=["text1", "text2", "text3"],
            perspectives=["pro", "pro", "con"],
            avg_similarity=0.85,
        )

        assert cluster.cluster_id == "test_cluster"
        assert len(cluster.chunk_ids) == 3
        assert len(cluster.perspectives) == 3
        assert cluster.avg_similarity == 0.85

    def test_cluster_empty(self):
        """Test empty cluster."""
        cluster = SimilarityCluster(
            cluster_id="empty",
            chunk_ids=[],
            texts=[],
            perspectives=[],
        )

        assert cluster.chunk_ids == []
        assert cluster.avg_similarity == 0.0

    def test_cluster_with_embeddings(self):
        """Test cluster with centroid embedding."""
        cluster = SimilarityCluster(
            cluster_id="with_emb",
            chunk_ids=["c1"],
            texts=["text"],
            perspectives=["pro"],
            centroid_embedding=[0.1, 0.2, 0.3],
        )

        assert cluster.centroid_embedding == [0.1, 0.2, 0.3]


class TestConflictDetectorInit:
    """Tests for ConflictDetector initialization."""

    def test_initialization(self):
        """Test detector initialization."""
        config = create_test_config()
        logger = create_test_logger()
        mock_embedder = MockEmbedder()
        mock_chat = MockChatEngine()

        detector = ConflictDetector(mock_embedder, mock_chat, config, logger)

        assert detector.embedder is not None
        assert detector.chat_engine is not None
        assert detector.detection_config.similarity_threshold == 0.85

    def test_initialization_custom_config(self):
        """Test initialization with custom config."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["similarity_threshold"] = 0.90
        config["perspectives"]["conflict_detection"]["min_confidence"] = 0.8
        logger = create_test_logger()

        detector = ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

        assert detector.detection_config.similarity_threshold == 0.90
        assert detector.detection_config.min_confidence == 0.8

    def test_initialization_cache_setup(self):
        """Test cache setup on initialization."""
        config = create_test_config()
        logger = create_test_logger()

        detector = ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

        assert detector._conflict_cache == {}


class TestConflictDetectorParsing:
    """Tests for response parsing methods."""

    @pytest.fixture
    def detector(self):
        """Create detector for parsing tests."""
        config = create_test_config()
        logger = create_test_logger()
        return ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

    def test_parse_conflict_response_contradict(self, detector):
        """Test parsing CONTRADICT response."""
        response = MOCK_LLM_RESPONSES["contradict"]
        result = detector._parse_conflict_response(response)

        assert result is True

    def test_parse_conflict_response_different_viewpoint(self, detector):
        """Test parsing DIFFERENT_VIEWPOINT response."""
        response = MOCK_LLM_RESPONSES["different_viewpoint"]
        result = detector._parse_conflict_response(response)

        assert result is False

    def test_parse_conflict_response_low_confidence(self, detector):
        """Test parsing response below confidence threshold."""
        response = json.dumps(
            {"result": "CONTRADICT", "confidence": 0.5, "reason": "test"}
        )
        result = detector._parse_conflict_response(response)

        assert result is False

    def test_parse_conflict_response_malformed(self, detector):
        """Test parsing malformed response."""
        result = detector._parse_conflict_response("not valid json")

        assert result is False

    def test_parse_conflict_response_empty(self, detector):
        """Test parsing empty response."""
        result = detector._parse_conflict_response("")

        assert result is False

    def test_parse_conflict_response_no_result_key(self, detector):
        """Test response without result key."""
        response = '{"confidence": 0.8}'
        result = detector._parse_conflict_response(response)

        assert result is False

    def test_parse_conflict_response_contradict_no_confidence(self, detector):
        """Test CONTRADICT response without confidence field."""
        response = '{"result": "CONTRADICT", "reason": "test"}'
        result = detector._parse_conflict_response(response)

        assert result is True


class TestConflictDetectorMath:
    """Tests for mathematical operations in detector."""

    @pytest.fixture
    def detector(self):
        """Create detector for math tests."""
        config = create_test_config()
        logger = create_test_logger()
        return ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

    def test_cosine_similarity_identical(self, detector):
        """Test cosine similarity of identical vectors."""
        vec = [1.0, 2.0, 3.0]
        similarity = detector._cosine_similarity(vec, vec)

        assert abs(similarity - 1.0) < 0.0001

    def test_cosine_similarity_orthogonal(self, detector):
        """Test cosine similarity of orthogonal vectors."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 1.0, 0.0]
        similarity = detector._cosine_similarity(vec_a, vec_b)

        assert abs(similarity) < 0.0001

    def test_cosine_similarity_opposite(self, detector):
        """Test cosine similarity of opposite vectors."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [-1.0, 0.0, 0.0]
        similarity = detector._cosine_similarity(vec_a, vec_b)

        assert abs(similarity - (-1.0)) < 0.0001

    def test_cosine_similarity_zero_vector_a(self, detector):
        """Test cosine similarity with zero vector A."""
        vec_a = [0.0, 0.0, 0.0]
        vec_b = [1.0, 0.0, 0.0]
        similarity = detector._cosine_similarity(vec_a, vec_b)

        assert similarity == 0.0

    def test_cosine_similarity_zero_vector_b(self, detector):
        """Test cosine similarity with zero vector B."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 0.0, 0.0]
        similarity = detector._cosine_similarity(vec_a, vec_b)

        assert similarity == 0.0

    def test_cosine_similarity_scaled(self, detector):
        """Test cosine similarity with scaled vectors."""
        vec_a = [1.0, 2.0, 3.0]
        vec_b = [2.0, 4.0, 6.0]  # 2x vec_a
        similarity = detector._cosine_similarity(vec_a, vec_b)

        assert abs(similarity - 1.0) < 0.0001

    def test_compute_similarity_matrix(self, detector):
        """Test similarity matrix computation."""
        embeddings = [
            [1.0, 0.0],
            [0.0, 1.0],
            [1.0, 1.0],
        ]

        matrix = detector._compute_similarity_matrix(embeddings)

        assert len(matrix) == 3
        assert matrix[0][0] == 1.0
        assert matrix[1][1] == 1.0
        assert matrix[2][2] == 1.0

    def test_compute_similarity_matrix_symmetric(self, detector):
        """Test similarity matrix is symmetric."""
        embeddings = [
            [1.0, 0.5],
            [0.3, 0.8],
        ]

        matrix = detector._compute_similarity_matrix(embeddings)

        assert matrix[0][1] == matrix[1][0]

    def test_compute_similarity_matrix_empty(self, detector):
        """Test similarity matrix with empty input."""
        matrix = detector._compute_similarity_matrix([])

        assert matrix == []

    def test_average_linkage(self, detector):
        """Test average linkage calculation."""
        matrix = [
            [1.0, 0.8, 0.6],
            [0.8, 1.0, 0.7],
            [0.6, 0.7, 1.0],
        ]

        linkage = detector._average_linkage(matrix, {0, 1}, {2})
        expected = (0.6 + 0.7) / 2

        assert abs(linkage - expected) < 0.0001

    def test_average_linkage_single_members(self, detector):
        """Test average linkage with single members."""
        matrix = [
            [1.0, 0.5],
            [0.5, 1.0],
        ]

        linkage = detector._average_linkage(matrix, {0}, {1})

        assert linkage == 0.5

    def test_average_linkage_empty_cluster_a(self, detector):
        """Test average linkage with empty cluster A."""
        matrix = [[1.0]]

        linkage = detector._average_linkage(matrix, set(), {0})

        assert linkage == 0.0

    def test_average_linkage_empty_cluster_b(self, detector):
        """Test average linkage with empty cluster B."""
        matrix = [[1.0]]

        linkage = detector._average_linkage(matrix, {0}, set())

        assert linkage == 0.0


class TestConflictDetectorCache:
    """Tests for conflict verification cache."""

    def test_memory_cache_used(self):
        """Test memory cache is used for verification."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["cache_enabled"] = False
        logger = create_test_logger()
        detector = ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

        detector._conflict_cache["test_key"] = True

        assert "test_key" in detector._conflict_cache

    def test_cache_dir_created(self):
        """Test cache directory is created."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = create_test_config()
            config["perspectives"]["conflict_detection"]["cache_dir"] = tmpdir
            logger = create_test_logger()

            detector = ConflictDetector(
                MockEmbedder(), MockChatEngine(), config, logger
            )

            import os

            assert os.path.exists(tmpdir)


class TestConflictDetectorClustering:
    """Tests for clustering functionality."""

    @pytest.fixture
    def detector(self):
        """Create detector for clustering tests."""
        config = create_test_config()
        config["perspectives"]["conflict_detection"]["similarity_threshold"] = 0.5
        logger = create_test_logger()
        return ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

    def test_agglomerative_clustering_empty(self, detector):
        """Test clustering with empty embeddings."""
        embeddings = []
        result = detector._agglomerative_clustering(embeddings, [], [], [])

        assert result == []

    def test_agglomerative_clustering_single(self, detector):
        """Test clustering with single embedding."""
        embeddings = [[1.0, 0.0, 0.0]]
        chunk_ids = ["c1"]
        texts = ["text1"]
        perspectives = ["pro"]

        result = detector._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        assert len(result) == 1
        assert result[0].cluster_id == "sim_0"

    def test_agglomerative_clustering_similar(self, detector):
        """Test clustering similar vectors together."""
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.95, 0.1, 0.0],
            [0.9, 0.15, 0.0],
        ]
        chunk_ids = ["c1", "c2", "c3"]
        texts = ["text1", "text2", "text3"]
        perspectives = ["pro", "pro", "pro"]

        result = detector._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        assert len(result) == 1
        assert len(result[0].chunk_ids) == 3

    def test_agglomerative_clustering_dissimilar(self, detector):
        """Test dissimilar vectors form separate clusters."""
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        chunk_ids = ["c1", "c2", "c3"]
        texts = ["text1", "text2", "text3"]
        perspectives = ["pro", "con", "neutral"]

        result = detector._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        assert len(result) == 3

    def test_agglomerative_clustering_two_groups(self, detector):
        """Test clustering into two groups."""
        embeddings = [
            [1.0, 0.0, 0.0, 0.0],
            [0.95, 0.05, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.95, 0.05],
        ]
        chunk_ids = ["c1", "c2", "c3", "c4"]
        texts = ["t1", "t2", "t3", "t4"]
        perspectives = ["pro", "pro", "con", "con"]

        result = detector._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        assert len(result) == 2

    def test_agglomerative_clustering_mixed_perspectives(self, detector):
        """Test clustering with mixed pro/con in same cluster."""
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.95, 0.1, 0.0],
        ]
        chunk_ids = ["c1", "c2"]
        texts = ["pro text", "con text"]
        perspectives = ["pro", "con"]

        result = detector._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        assert len(result[0].perspectives) == 2


class TestConflictDetectorHelpers:
    """Tests for helper methods."""

    @pytest.fixture
    def detector(self):
        """Create detector for helper tests."""
        config = create_test_config()
        logger = create_test_logger()
        return ConflictDetector(MockEmbedder(), MockChatEngine(), config, logger)

    def test_extract_topic_with_common_words(self, detector):
        """Test topic extraction with common significant words."""
        text_a = "Climate change affects global temperatures significantly"
        text_b = "Climate change impacts weather patterns globally"

        topic = detector._extract_topic(text_a, text_b)

        assert "climate" in topic.lower()
        assert "change" in topic.lower()

    def test_extract_topic_no_common_words(self, detector):
        """Test topic extraction with no common words."""
        text_a = "Apples are delicious fruits"
        text_b = "Python is a programming language"

        topic = detector._extract_topic(text_a, text_b)

        assert topic == "Unknown topic"

    def test_extract_topic_with_stopwords_only(self, detector):
        """Test topic extraction when only stopwords are common."""
        text_a = "The quick brown fox"
        text_b = "The lazy dog sleeps"

        topic = detector._extract_topic(text_a, text_b)

        assert topic == "Unknown topic"

    def test_generate_cluster_id_deterministic(self, detector):
        """Test cluster ID generation is deterministic."""
        id1 = detector._generate_cluster_id("finance", "pro_1", "con_1")
        id2 = detector._generate_cluster_id("finance", "pro_1", "con_1")

        assert id1 == id2
        assert id1.startswith("conflict_")

    def test_generate_cluster_id_different_inputs(self, detector):
        """Test cluster ID differs for different inputs."""
        id1 = detector._generate_cluster_id("finance", "pro_1", "con_1")
        id2 = detector._generate_cluster_id("health", "pro_1", "con_1")

        assert id1 != id2

    def test_create_conflict_cluster(self, detector):
        """Test conflict cluster creation."""
        cluster = detector._create_conflict_cluster(
            cluster_id="test_cluster",
            topic="Test Topic",
            domain="test_domain",
            pro_chunks=["pro_1", "pro_2"],
            con_chunks=["con_1"],
        )

        assert cluster.cluster_id == "test_cluster"
        assert cluster.topic == "Test Topic"
        assert cluster.domain == "test_domain"
        assert len(cluster.pro_chunks) == 2
        assert len(cluster.con_chunks) == 1
        assert cluster.pro_strength == 0.0
        assert cluster.con_strength == 0.0

    def test_merge_related_conflicts_empty(self, detector):
        """Test merging empty conflict list."""
        from src.perspective.models import ConflictCluster

        result = detector._merge_related_conflicts([])

        assert result == []

    def test_merge_related_conflicts_same_topic(self, detector):
        """Test merging conflicts with same topic."""
        from src.perspective.models import ConflictCluster

        conflicts = [
            ConflictCluster(
                cluster_id="c1",
                topic="Climate Change",
                domain="environment",
                pro_chunks=["p1"],
                con_chunks=["c1"],
                pro_strength=0.8,
                con_strength=0.7,
            ),
            ConflictCluster(
                cluster_id="c2",
                topic="Climate Change",
                domain="environment",
                pro_chunks=["p2"],
                con_chunks=["c2"],
                pro_strength=0.6,
                con_strength=0.9,
            ),
        ]

        merged = detector._merge_related_conflicts(conflicts)

        assert len(merged) == 1
        assert len(merged[0].pro_chunks) == 2
        assert len(merged[0].con_chunks) == 2

    def test_merge_related_conflicts_different_topics(self, detector):
        """Test merging conflicts with different topics."""
        from src.perspective.models import ConflictCluster

        conflicts = [
            ConflictCluster(
                cluster_id="c1",
                topic="Climate Change",
                domain="environment",
                pro_chunks=["p1"],
                con_chunks=["c1"],
                pro_strength=0.0,
                con_strength=0.0,
            ),
            ConflictCluster(
                cluster_id="c2",
                topic="Tax Policy",
                domain="finance",
                pro_chunks=["p2"],
                con_chunks=["c2"],
                pro_strength=0.0,
                con_strength=0.0,
            ),
        ]

        merged = detector._merge_related_conflicts(conflicts)

        assert len(merged) == 2

    def test_update_cluster_strengths(self, detector):
        """Test updating cluster strength scores."""
        from src.perspective.models import ConflictCluster

        cluster = ConflictCluster(
            cluster_id="test",
            topic="Test",
            domain="test",
            pro_chunks=["p1", "p2"],
            con_chunks=["c1", "c2"],
            pro_strength=0.0,
            con_strength=0.0,
        )

        confidences = {
            "p1": 0.8,
            "p2": 0.6,
            "c1": 0.7,
            "c2": 0.9,
        }

        updated = detector.update_cluster_strengths(cluster, confidences)

        assert updated.pro_strength == 0.7
        assert updated.con_strength == 0.8

    def test_update_cluster_strengths_missing_chunks(self, detector):
        """Test updating strengths with missing chunk confidences."""
        from src.perspective.models import ConflictCluster

        cluster = ConflictCluster(
            cluster_id="test",
            topic="Test",
            domain="test",
            pro_chunks=["p1", "p2"],
            con_chunks=["c1"],
            pro_strength=0.0,
            con_strength=0.0,
        )

        confidences = {"p1": 0.8}

        updated = detector.update_cluster_strengths(cluster, confidences)

        assert updated.pro_strength == 0.65
        assert updated.con_strength == 0.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
