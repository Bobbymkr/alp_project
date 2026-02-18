"""
Conflict Detection Engine

This module detects and clusters contradictory statements
using a hybrid approach:
1. Semantic clustering using existing embeddings
2. LLM-based contradiction verification

The goal is to identify genuine conflicts (contradictions) rather
than just different viewpoints or perspectives on related topics.
"""

import asyncio
import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.perspective.models import (
    ConflictCluster,
    PerspectiveMetadata,
    PerspectiveType,
)
from src.perspective.prompts import build_conflict_prompt


@dataclass
class ConflictDetectionConfig:
    """Configuration for conflict detection."""

    similarity_threshold: float = 0.85
    min_confidence: float = 0.7
    min_chunks_per_cluster: int = 2
    max_clusters_per_domain: int = 100
    cache_enabled: bool = True
    cache_dir: str = "data/conflict_cache"


@dataclass
class SimilarityCluster:
    """Temporary cluster for similarity-based grouping."""

    cluster_id: str
    chunk_ids: List[str]
    texts: List[str]
    perspectives: List[str]
    centroid_embedding: Optional[List[float]] = None
    avg_similarity: float = 0.0


class ConflictDetector:
    """
    Detects conflicts between opposing perspectives.

    Two-phase approach:
    1. Semantic Clustering: Group chunks by topic similarity
    2. Contradiction Verification: Use LLM to verify actual conflicts

    Usage:
        from src.ingestion.embedding_generator import EmbeddingGenerator
        from src.perspective import ConflictDetector

        detector = ConflictDetector(embedder, chat_engine, config, logger)
        conflicts = await detector.detect_conflicts(chunks, domain="finance")
    """

    def __init__(
        self,
        embedder: Any,
        chat_engine: Any,
        config: Dict[str, Any],
        logger: logging.Logger,
    ):
        """
        Initialize conflict detector.

        Args:
            embedder: EmbeddingGenerator instance for semantic similarity
            chat_engine: ChatEngine instance for LLM verification
            config: Configuration dictionary
            logger: Logger instance
        """
        self.embedder = embedder
        self.chat_engine = chat_engine
        self.config = config
        self.logger = logger

        perspective_config = config.get("perspectives", {})
        conflict_config = perspective_config.get("conflict_detection", {})

        self.detection_config = ConflictDetectionConfig(
            similarity_threshold=conflict_config.get("similarity_threshold", 0.85),
            min_confidence=conflict_config.get("min_confidence", 0.7),
            min_chunks_per_cluster=conflict_config.get("min_chunks_per_cluster", 2),
            max_clusters_per_domain=conflict_config.get("max_clusters_per_domain", 100),
            cache_enabled=conflict_config.get("cache_enabled", True),
            cache_dir=conflict_config.get("cache_dir", "data/conflict_cache"),
        )

        self._conflict_cache: Dict[str, bool] = {}
        self._setup_cache()

        self.logger.info("ConflictDetector initialized")

    def _setup_cache(self) -> None:
        """Setup conflict verification cache."""
        if self.detection_config.cache_enabled:
            os.makedirs(self.detection_config.cache_dir, exist_ok=True)

    async def detect_conflicts(
        self,
        chunks: List[Dict[str, Any]],
        domain: str = "general",
    ) -> List[ConflictCluster]:
        """
        Detect conflicts in a set of chunks.

        Args:
            chunks: List of chunk dictionaries with 'text', 'chunk_id',
                    'perspective_type', and 'embedding' (optional)
            domain: Domain context for conflict clustering

        Returns:
            List of ConflictCluster objects
        """
        start_time = time.time()
        self.logger.info(
            f"Starting conflict detection for {len(chunks)} chunks in domain '{domain}'"
        )

        similarity_clusters = await self._cluster_by_similarity(chunks)

        self.logger.info(f"Found {len(similarity_clusters)} similarity clusters")

        conflict_clusters = []

        for cluster in similarity_clusters:
            if len(cluster.chunk_ids) < self.detection_config.min_chunks_per_cluster:
                continue

            pro_chunks = []
            con_chunks = []

            for idx, perspective in enumerate(cluster.perspectives):
                if perspective == PerspectiveType.PRO.value:
                    pro_chunks.append((cluster.chunk_ids[idx], cluster.texts[idx]))
                elif perspective == PerspectiveType.CON.value:
                    con_chunks.append((cluster.chunk_ids[idx], cluster.texts[idx]))

            if not pro_chunks or not con_chunks:
                continue

            for pro_id, pro_text in pro_chunks:
                for con_id, con_text in con_chunks:
                    is_conflict = await self._verify_contradiction(pro_text, con_text)

                    if is_conflict:
                        conflict = self._create_conflict_cluster(
                            cluster_id=self._generate_cluster_id(
                                domain, pro_id, con_id
                            ),
                            topic=self._extract_topic(pro_text, con_text),
                            domain=domain,
                            pro_chunks=[pro_id],
                            con_chunks=[con_id],
                        )
                        conflict_clusters.append(conflict)

                        if (
                            len(conflict_clusters)
                            >= self.detection_config.max_clusters_per_domain
                        ):
                            break

                if (
                    len(conflict_clusters)
                    >= self.detection_config.max_clusters_per_domain
                ):
                    break

            if len(conflict_clusters) >= self.detection_config.max_clusters_per_domain:
                break

        merged_conflicts = self._merge_related_conflicts(conflict_clusters)

        elapsed = time.time() - start_time
        self.logger.info(
            f"Conflict detection complete: {len(merged_conflicts)} conflicts "
            f"found in {elapsed:.2f}s"
        )

        return merged_conflicts

    async def _cluster_by_similarity(
        self,
        chunks: List[Dict[str, Any]],
    ) -> List[SimilarityCluster]:
        """
        Cluster chunks by semantic similarity.

        Uses existing embeddings or generates new ones.

        Args:
            chunks: List of chunk dictionaries

        Returns:
            List of SimilarityCluster objects
        """
        embeddings = []
        chunk_ids = []
        texts = []
        perspectives = []

        for chunk in chunks:
            text = chunk.get("text", chunk.get("page_content", ""))
            embedding = chunk.get("embedding")

            if embedding is None:
                embeddings.append(None)
            else:
                embeddings.append(embedding)

            chunk_ids.append(chunk.get("chunk_id", chunk.get("id", "")))
            texts.append(text)

            metadata = chunk.get("metadata", chunk)
            perspectives.append(
                metadata.get("perspective_type", PerspectiveType.NEUTRAL.value)
            )

        missing_embeddings = [i for i, e in enumerate(embeddings) if e is None]
        if missing_embeddings:
            self.logger.info(
                f"Generating embeddings for {len(missing_embeddings)} chunks"
            )
            new_embeddings = self.embedder.generate_embeddings(
                [texts[i] for i in missing_embeddings]
            )
            for idx, emb_idx in enumerate(missing_embeddings):
                embeddings[emb_idx] = new_embeddings[idx]

        clusters = self._agglomerative_clustering(
            embeddings, chunk_ids, texts, perspectives
        )

        return clusters

    def _agglomerative_clustering(
        self,
        embeddings: List[List[float]],
        chunk_ids: List[str],
        texts: List[str],
        perspectives: List[str],
    ) -> List[SimilarityCluster]:
        """
        Simple agglomerative clustering based on cosine similarity.

        Args:
            embeddings: List of embedding vectors
            chunk_ids: List of chunk IDs
            texts: List of text content
            perspectives: List of perspective types

        Returns:
            List of SimilarityCluster objects
        """
        n = len(embeddings)
        if n == 0:
            return []

        similarity_matrix = self._compute_similarity_matrix(embeddings)

        cluster_labels = list(range(n))
        cluster_members: Dict[int, Set[int]] = {i: {i} for i in range(n)}

        active_clusters = set(range(n))
        max_sim = 0.0

        while len(active_clusters) > 1:
            max_sim = -1
            merge_pair = None

            active_list = sorted(active_clusters)
            for i in range(len(active_list)):
                for j in range(i + 1, len(active_list)):
                    ci, cj = active_list[i], active_list[j]

                    avg_sim = self._average_linkage(
                        similarity_matrix, cluster_members[ci], cluster_members[cj]
                    )

                    if avg_sim > max_sim:
                        max_sim = avg_sim
                        merge_pair = (ci, cj)

            if max_sim < self.detection_config.similarity_threshold:
                break

            if merge_pair is None:
                break

            ci, cj = merge_pair
            cluster_members[ci] = cluster_members[ci] | cluster_members[cj]
            active_clusters.remove(cj)
            del cluster_members[cj]

        clusters = []
        for cluster_id, members in cluster_members.items():
            member_list = sorted(members)

            cluster = SimilarityCluster(
                cluster_id=f"sim_{cluster_id}",
                chunk_ids=[chunk_ids[i] for i in member_list],
                texts=[texts[i] for i in member_list],
                perspectives=[perspectives[i] for i in member_list],
                avg_similarity=max_sim if members else 0.0,
            )
            clusters.append(cluster)

        return clusters

    def _compute_similarity_matrix(
        self,
        embeddings: List[List[float]],
    ) -> List[List[float]]:
        """Compute pairwise cosine similarity matrix."""
        import math

        n = len(embeddings)
        matrix = [[0.0] * n for _ in range(n)]

        for i in range(n):
            matrix[i][i] = 1.0
            for j in range(i + 1, n):
                sim = self._cosine_similarity(embeddings[i], embeddings[j])
                matrix[i][j] = sim
                matrix[j][i] = sim

        return matrix

    def _cosine_similarity(
        self,
        vec_a: List[float],
        vec_b: List[float],
    ) -> float:
        """Compute cosine similarity between two vectors."""
        import math

        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    def _average_linkage(
        self,
        similarity_matrix: List[List[float]],
        members_a: Set[int],
        members_b: Set[int],
    ) -> float:
        """Compute average linkage between two clusters."""
        total_sim = 0.0
        count = 0

        for i in members_a:
            for j in members_b:
                total_sim += similarity_matrix[i][j]
                count += 1

        return total_sim / count if count > 0 else 0.0

    async def _verify_contradiction(
        self,
        text_a: str,
        text_b: str,
    ) -> bool:
        """
        Use LLM to verify if two texts actually contradict.

        Caches results to avoid repeated verification.

        Args:
            text_a: First text
            text_b: Second text

        Returns:
            True if texts contradict each other
        """
        cache_key = hashlib.sha256(f"{text_a}|||{text_b}".encode()).hexdigest()[:16]

        if cache_key in self._conflict_cache:
            return self._conflict_cache[cache_key]

        if self.detection_config.cache_enabled:
            cache_file = Path(self.detection_config.cache_dir) / f"{cache_key}.json"
            if cache_file.exists():
                try:
                    with open(cache_file, "r") as f:
                        cached = json.load(f)
                    self._conflict_cache[cache_key] = cached.get("is_conflict", False)
                    return self._conflict_cache[cache_key]
                except Exception:
                    pass

        try:
            prompt = build_conflict_prompt(text_a, text_b)

            if hasattr(self.chat_engine, "generate_answer_async"):
                response = await self.chat_engine.generate_answer_async(prompt)
            else:
                response = self.chat_engine.generate_answer(prompt)

            is_conflict = self._parse_conflict_response(response)

            self._conflict_cache[cache_key] = is_conflict

            if self.detection_config.cache_enabled:
                cache_file = Path(self.detection_config.cache_dir) / f"{cache_key}.json"
                try:
                    with open(cache_file, "w") as f:
                        json.dump({"is_conflict": is_conflict}, f)
                except Exception:
                    pass

            return is_conflict

        except Exception as e:
            self.logger.warning(f"Conflict verification failed: {e}")
            return False

    def _parse_conflict_response(self, response: str) -> bool:
        """Parse LLM response for conflict verification."""
        import re

        response_lower = response.lower()

        if "contradict" in response_lower:
            confidence_match = re.search(r'"confidence"[:\s]+([0-9.]+)', response)
            if confidence_match:
                confidence = float(confidence_match.group(1))
                if confidence >= self.detection_config.min_confidence:
                    return "different_viewpoint" not in response_lower
            else:
                return "different_viewpoint" not in response_lower

        return False

    def _create_conflict_cluster(
        self,
        cluster_id: str,
        topic: str,
        domain: str,
        pro_chunks: List[str],
        con_chunks: List[str],
    ) -> ConflictCluster:
        """Create a ConflictCluster from detected conflict."""
        return ConflictCluster(
            cluster_id=cluster_id,
            topic=topic,
            domain=domain,
            pro_chunks=pro_chunks,
            con_chunks=con_chunks,
            pro_strength=0.0,
            con_strength=0.0,
        )

    def _generate_cluster_id(self, domain: str, pro_id: str, con_id: str) -> str:
        """Generate unique cluster ID."""
        combined = f"{domain}_{pro_id}_{con_id}"
        hash_val = hashlib.sha256(combined.encode()).hexdigest()[:12]
        return f"conflict_{hash_val}"

    def _extract_topic(self, text_a: str, text_b: str) -> str:
        """Extract topic from conflicting texts."""
        words_a = set(text_a.lower().split())
        words_b = set(text_b.lower().split())

        common = words_a & words_b

        stopwords = {
            "the",
            "a",
            "an",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "being",
            "have",
            "has",
            "had",
            "do",
            "does",
            "did",
            "will",
            "would",
            "could",
            "should",
            "may",
            "might",
            "must",
            "shall",
            "can",
            "of",
            "to",
            "in",
            "for",
            "on",
            "with",
            "at",
            "by",
            "from",
            "as",
            "into",
            "through",
            "during",
            "before",
            "after",
            "above",
            "below",
            "between",
            "under",
            "again",
            "further",
            "then",
            "once",
            "here",
            "there",
            "when",
            "where",
            "why",
            "how",
            "all",
            "each",
            "few",
            "more",
            "most",
            "other",
            "some",
            "such",
            "no",
            "nor",
            "not",
            "only",
            "own",
            "same",
            "so",
            "than",
            "too",
            "very",
            "s",
            "t",
            "and",
            "but",
            "if",
            "or",
            "because",
            "until",
            "while",
            "this",
            "that",
            "these",
            "those",
        }

        significant = [w for w in common if w not in stopwords and len(w) > 3]

        if significant:
            return " ".join(significant[:5])

        return "Unknown topic"

    def _merge_related_conflicts(
        self,
        conflicts: List[ConflictCluster],
    ) -> List[ConflictCluster]:
        """Merge conflicts with overlapping chunks."""
        if not conflicts:
            return []

        merged: Dict[str, ConflictCluster] = {}

        for conflict in conflicts:
            topic_key = conflict.topic.lower()[:50]

            if topic_key in merged:
                existing = merged[topic_key]
                existing.pro_chunks = list(
                    set(existing.pro_chunks + conflict.pro_chunks)
                )
                existing.con_chunks = list(
                    set(existing.con_chunks + conflict.con_chunks)
                )
            else:
                merged[topic_key] = conflict

        return list(merged.values())

    def update_cluster_strengths(
        self,
        cluster: ConflictCluster,
        chunk_confidences: Dict[str, float],
    ) -> ConflictCluster:
        """
        Update strength scores for a conflict cluster.

        Args:
            cluster: ConflictCluster to update
            chunk_confidences: Dictionary of chunk_id -> confidence

        Returns:
            Updated ConflictCluster
        """
        pro_strengths = [chunk_confidences.get(cid, 0.5) for cid in cluster.pro_chunks]
        con_strengths = [chunk_confidences.get(cid, 0.5) for cid in cluster.con_chunks]

        if pro_strengths:
            cluster.pro_strength = sum(pro_strengths) / len(pro_strengths)
        if con_strengths:
            cluster.con_strength = sum(con_strengths) / len(con_strengths)

        cluster.calculate_consensus()

        return cluster


def create_conflict_detector(
    embedder: Any,
    chat_engine: Any,
    config: Dict[str, Any],
    logger: logging.Logger,
) -> ConflictDetector:
    """
    Factory function to create ConflictDetector.

    Args:
        embedder: EmbeddingGenerator instance
        chat_engine: ChatEngine instance
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        ConflictDetector instance
    """
    return ConflictDetector(embedder, chat_engine, config, logger)
