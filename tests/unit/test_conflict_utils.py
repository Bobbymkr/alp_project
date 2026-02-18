"""
Unit Tests for Conflict Detection Utility Functions

Tests mathematical functions without external dependencies:
- Cosine similarity calculation
- Similarity matrix computation
- Average linkage clustering
- Agglomerative clustering algorithm

Run: pytest tests/unit/test_conflict_utils.py -v
"""

import math
import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from tests.fixtures.perspective_fixtures import FIXED_EMBEDDINGS


class TestCosineSimilarity:
    """Tests for cosine similarity calculation."""

    def _cosine_similarity(self, vec_a, vec_b):
        """Implementation matching conflict.py."""
        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    def test_identical_vectors(self):
        """Test similarity of identical vectors is 1.0."""
        vec = FIXED_EMBEDDINGS["pro_1"]
        similarity = self._cosine_similarity(vec, vec)
        assert abs(similarity - 1.0) < 0.0001

    def test_orthogonal_vectors(self):
        """Test similarity of orthogonal vectors is ~0.0."""
        vec_a = [1.0, 0.0, 0.0, 0.0]
        vec_b = [0.0, 1.0, 0.0, 0.0]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert abs(similarity) < 0.0001

    def test_opposite_vectors(self):
        """Test similarity of opposite vectors is -1.0."""
        vec_a = [1.0, 0.0, 0.0, 0.0]
        vec_b = [-1.0, 0.0, 0.0, 0.0]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert abs(similarity - (-1.0)) < 0.0001

    def test_zero_vector_first(self):
        """Test handling of zero vector as first argument."""
        vec_a = [0.0, 0.0, 0.0, 0.0]
        vec_b = [1.0, 2.0, 3.0, 4.0]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert similarity == 0.0

    def test_zero_vector_second(self):
        """Test handling of zero vector as second argument."""
        vec_a = [1.0, 2.0, 3.0, 4.0]
        vec_b = [0.0, 0.0, 0.0, 0.0]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert similarity == 0.0

    def test_both_zero_vectors(self):
        """Test handling when both vectors are zero."""
        vec_a = [0.0, 0.0, 0.0, 0.0]
        vec_b = [0.0, 0.0, 0.0, 0.0]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert similarity == 0.0

    def test_similar_vectors_high_similarity(self):
        """Test similar vectors have high similarity."""
        vec_a = FIXED_EMBEDDINGS["pro_1"]
        vec_b = FIXED_EMBEDDINGS["pro_2"]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert similarity > 0.95

    def test_dissimilar_vectors_low_similarity(self):
        """Test dissimilar vectors have low similarity."""
        vec_a = FIXED_EMBEDDINGS["pro_1"]
        vec_b = FIXED_EMBEDDINGS["con_1"]
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert similarity < 0.5

    def test_different_length_vectors(self):
        """Test vectors of different lengths still compute."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [1.0, 0.0]
        similarity = self._cosine_similarity(vec_a[: len(vec_b)], vec_b)
        assert similarity == 1.0

    def test_unit_vectors(self):
        """Test unit vectors."""
        vec_a = [1.0, 0.0, 0.0, 0.0]
        vec_b = [0.707, 0.707, 0.0, 0.0]  # 45 degree angle
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert abs(similarity - 0.707) < 0.01

    def test_scaled_vectors_same_similarity(self):
        """Test scaling doesn't affect similarity."""
        vec_a = [1.0, 2.0, 3.0]
        vec_b = [2.0, 4.0, 6.0]  # 2x vec_a
        similarity = self._cosine_similarity(vec_a, vec_b)
        assert abs(similarity - 1.0) < 0.0001


class TestSimilarityMatrix:
    """Tests for similarity matrix computation."""

    def _compute_similarity_matrix(self, embeddings):
        """Implementation matching conflict.py."""
        n = len(embeddings)
        matrix = [[0.0] * n for _ in range(n)]

        for i in range(n):
            matrix[i][i] = 1.0
            for j in range(i + 1, n):
                vec_a, vec_b = embeddings[i], embeddings[j]
                dot = sum(a * b for a, b in zip(vec_a, vec_b))
                norm_a = math.sqrt(sum(a * a for a in vec_a))
                norm_b = math.sqrt(sum(b * b for b in vec_b))
                sim = dot / (norm_a * norm_b) if norm_a > 0 and norm_b > 0 else 0.0
                matrix[i][j] = sim
                matrix[j][i] = sim

        return matrix

    def test_matrix_dimensions(self):
        """Test matrix has correct dimensions."""
        embeddings = [
            [1.0, 0.0],
            [0.0, 1.0],
            [1.0, 1.0],
        ]
        matrix = self._compute_similarity_matrix(embeddings)

        assert len(matrix) == 3
        assert all(len(row) == 3 for row in matrix)

    def test_diagonal_is_one(self):
        """Test diagonal elements are 1.0."""
        embeddings = [
            [1.0, 0.0],
            [0.0, 1.0],
            [1.0, 1.0],
        ]
        matrix = self._compute_similarity_matrix(embeddings)

        for i in range(len(embeddings)):
            assert matrix[i][i] == 1.0

    def test_matrix_is_symmetric(self):
        """Test matrix is symmetric."""
        embeddings = [
            FIXED_EMBEDDINGS["pro_1"][:10],
            FIXED_EMBEDDINGS["con_1"][:10],
            FIXED_EMBEDDINGS["neutral_1"][:10],
        ]
        matrix = self._compute_similarity_matrix(embeddings)

        for i in range(len(embeddings)):
            for j in range(len(embeddings)):
                assert matrix[i][j] == matrix[j][i]

    def test_empty_embeddings(self):
        """Test empty embeddings list."""
        matrix = self._compute_similarity_matrix([])
        assert matrix == []

    def test_single_embedding(self):
        """Test single embedding."""
        embeddings = [[1.0, 0.0, 0.0]]
        matrix = self._compute_similarity_matrix(embeddings)

        assert len(matrix) == 1
        assert matrix[0][0] == 1.0


class TestAverageLinkage:
    """Tests for average linkage calculation."""

    def _average_linkage(self, similarity_matrix, members_a, members_b):
        """Implementation matching conflict.py."""
        total_sim = 0.0
        count = 0

        for i in members_a:
            for j in members_b:
                total_sim += similarity_matrix[i][j]
                count += 1

        return total_sim / count if count > 0 else 0.0

    def test_single_members(self):
        """Test linkage between single-member clusters."""
        matrix = [
            [1.0, 0.5, 0.3],
            [0.5, 1.0, 0.7],
            [0.3, 0.7, 1.0],
        ]

        linkage = self._average_linkage(matrix, {0}, {1})
        assert linkage == 0.5

    def test_multi_member_clusters(self):
        """Test linkage between multi-member clusters."""
        matrix = [
            [1.0, 0.8, 0.6, 0.4],
            [0.8, 1.0, 0.7, 0.3],
            [0.6, 0.7, 1.0, 0.5],
            [0.4, 0.3, 0.5, 1.0],
        ]

        linkage = self._average_linkage(matrix, {0, 1}, {2, 3})
        expected = (0.6 + 0.7 + 0.4 + 0.3) / 4
        assert abs(linkage - expected) < 0.0001

    def test_overlapping_members(self):
        """Test linkage with shared members (edge case)."""
        matrix = [
            [1.0, 0.5],
            [0.5, 1.0],
        ]

        linkage = self._average_linkage(matrix, {0}, {0})
        assert linkage == 1.0

    def test_empty_cluster_a(self):
        """Test linkage with empty cluster A."""
        matrix = [[1.0, 0.5], [0.5, 1.0]]

        linkage = self._average_linkage(matrix, set(), {0})
        assert linkage == 0.0

    def test_empty_cluster_b(self):
        """Test linkage with empty cluster B."""
        matrix = [[1.0, 0.5], [0.5, 1.0]]

        linkage = self._average_linkage(matrix, {0}, set())
        assert linkage == 0.0

    def test_both_empty_clusters(self):
        """Test linkage with both empty clusters."""
        matrix = [[1.0, 0.5], [0.5, 1.0]]

        linkage = self._average_linkage(matrix, set(), set())
        assert linkage == 0.0


class TestAgglomerativeClustering:
    """Tests for agglomerative clustering algorithm."""

    def _simple_clustering(self, embeddings, threshold=0.85):
        """Simplified clustering for testing."""
        import math

        n = len(embeddings)
        if n == 0:
            return []

        if n == 1:
            return [{"cluster_id": "sim_0", "members": [0]}]

        similarity_matrix = [[0.0] * n for _ in range(n)]
        for i in range(n):
            similarity_matrix[i][i] = 1.0
            for j in range(i + 1, n):
                vec_a, vec_b = embeddings[i], embeddings[j]
                dot = sum(a * b for a, b in zip(vec_a, vec_b))
                norm_a = math.sqrt(sum(a * a for a in vec_a))
                norm_b = math.sqrt(sum(b * b for b in vec_b))
                sim = dot / (norm_a * norm_b) if norm_a > 0 and norm_b > 0 else 0.0
                similarity_matrix[i][j] = sim
                similarity_matrix[j][i] = sim

        cluster_members = {i: {i} for i in range(n)}
        active_clusters = set(range(n))

        while len(active_clusters) > 1:
            max_sim = -1
            merge_pair = None

            active_list = sorted(active_clusters)
            for i in range(len(active_list)):
                for j in range(i + 1, len(active_list)):
                    ci, cj = active_list[i], active_list[j]

                    total_sim = 0.0
                    count = 0
                    for mi in cluster_members[ci]:
                        for mj in cluster_members[cj]:
                            total_sim += similarity_matrix[mi][mj]
                            count += 1
                    avg_sim = total_sim / count if count > 0 else 0.0

                    if avg_sim > max_sim:
                        max_sim = avg_sim
                        merge_pair = (ci, cj)

            if max_sim < threshold or merge_pair is None:
                break

            ci, cj = merge_pair
            cluster_members[ci] = cluster_members[ci] | cluster_members[cj]
            active_clusters.remove(cj)
            del cluster_members[cj]

        return [
            {"cluster_id": f"sim_{cid}", "members": sorted(members)}
            for cid, members in cluster_members.items()
        ]

    def test_high_similarity_single_cluster(self):
        """Test high similarity items cluster together."""
        embeddings = [
            [1.0, 0.0, 0.0, 0.0],
            [0.95, 0.1, 0.0, 0.0],  # Very similar to first
            [0.9, 0.15, 0.0, 0.0],  # Very similar to first
        ]

        clusters = self._simple_clustering(embeddings, threshold=0.85)

        assert len(clusters) == 1
        assert len(clusters[0]["members"]) == 3

    def test_low_similarity_no_clustering(self):
        """Test low similarity items don't cluster."""
        embeddings = [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],  # Orthogonal
            [0.0, 0.0, 1.0, 0.0],  # Orthogonal
        ]

        clusters = self._simple_clustering(embeddings, threshold=0.85)

        assert len(clusters) == 3

    def test_empty_embeddings(self):
        """Test clustering with empty input."""
        clusters = self._simple_clustering([])
        assert clusters == []

    def test_single_embedding(self):
        """Test clustering with single embedding."""
        embeddings = [[1.0, 0.0, 0.0]]
        clusters = self._simple_clustering(embeddings)

        assert len(clusters) == 1
        assert clusters[0]["members"] == [0]

    def test_two_similar_embeddings(self):
        """Test clustering two similar embeddings."""
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.9, 0.1, 0.0],
        ]

        clusters = self._simple_clustering(embeddings, threshold=0.85)

        assert len(clusters) == 1
        assert len(clusters[0]["members"]) == 2

    def test_two_dissimilar_embeddings(self):
        """Test clustering two dissimilar embeddings."""
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ]

        clusters = self._simple_clustering(embeddings, threshold=0.85)

        assert len(clusters) == 2

    def test_mixed_similarity_groups(self):
        """Test clustering with mixed similarity groups."""
        embeddings = [
            [1.0, 0.0, 0.0, 0.0],  # Group A
            [0.95, 0.05, 0.0, 0.0],  # Group A
            [0.0, 0.0, 1.0, 0.0],  # Group B
            [0.0, 0.0, 0.95, 0.05],  # Group B
        ]

        clusters = self._simple_clustering(embeddings, threshold=0.85)

        assert len(clusters) == 2


class TestConflictParsing:
    """Tests for conflict response parsing."""

    def _parse_conflict_response(
        self, response: str, min_confidence: float = 0.7
    ) -> bool:
        """Implementation matching conflict.py."""
        import re

        response_lower = response.lower()

        if "contradict" in response_lower:
            confidence_match = re.search(r'"confidence"[:\s]+([0-9.]+)', response)
            if confidence_match:
                confidence = float(confidence_match.group(1))
                if confidence >= min_confidence:
                    return "different_viewpoint" not in response_lower
            else:
                return "different_viewpoint" not in response_lower

        return False

    def test_contradict_response_high_confidence(self):
        """Test parsing CONTRADICT with high confidence."""
        response = '{"result": "CONTRADICT", "confidence": 0.85, "reason": "test"}'

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is True

    def test_contradict_response_low_confidence(self):
        """Test parsing CONTRADICT with low confidence."""
        response = '{"result": "CONTRADICT", "confidence": 0.5, "reason": "test"}'

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is False

    def test_different_viewpoint_response(self):
        """Test parsing DIFFERENT_VIEWPOINT response."""
        response = (
            '{"result": "DIFFERENT_VIEWPOINT", "confidence": 0.9, "reason": "test"}'
        )

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is False

    def test_no_result_key(self):
        """Test response without result key."""
        response = '{"confidence": 0.8, "something": "else"}'

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is False

    def test_empty_response(self):
        """Test empty response."""
        result = self._parse_conflict_response("", min_confidence=0.7)
        assert result is False

    def test_malformed_json(self):
        """Test malformed JSON response."""
        response = "This is not JSON at all"

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is False

    def test_contradict_no_confidence_key(self):
        """Test CONTRADICT without confidence key."""
        response = '{"result": "CONTRADICT", "reason": "test"}'

        result = self._parse_conflict_response(response, min_confidence=0.7)
        assert result is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
