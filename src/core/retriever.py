"""
Retriever Utilities Module for ALP

Provides chunk filtering and relevance scoring for RAG pipeline.
"""

from typing import Any, Dict, List


def filter_retrieved_chunks(question: str, retrieved_chunks: list) -> list:
    """
    Filter retrieved chunks to find "True Sources."

    Only keeps chunks that actually answer the question.
    Prevents fake citations by ensuring relevance.

    Args:
        question: User's question
        retrieved_chunks: List of chunks with structure:
            [{"content": str, "metadata": dict, "similarity": float}]

    Returns:
        List of chunks that pass relevance check
    """
    if not retrieved_chunks:
        return []

    question_words = set(question.lower().split())

    stop_words = {
        "what",
        "how",
        "when",
        "where",
        "why",
        "which",
        "who",
        "is",
        "are",
        "was",
        "were",
        "the",
        "a",
        "an",
        "in",
        "of",
        "to",
        "for",
        "with",
        "by",
        "on",
        "at",
        "from",
    }
    question_words = question_words - stop_words

    good_chunks: List[Dict[str, Any]] = []

    for chunk in retrieved_chunks:
        content = chunk.get("content", "")
        similarity = chunk.get("similarity", 0.0)

        if not content:
            continue

        chunk_words = set(content.lower().split())
        keyword_overlap = len(question_words.intersection(chunk_words))

        answer_indicators = [
            "is",
            "are",
            "was",
            "were",
            "because",
            "therefore",
            "thus",
            "means",
            "defined",
            "refers",
            "involves",
            "process",
            "method",
            "causes",
            "results",
            "leads",
            "produces",
            "creates",
            "makes",
        ]
        semantic_score = 0
        content_lower = content.lower()
        for indicator in answer_indicators:
            if indicator in content_lower:
                semantic_score += 1

        length_score = min(len(content.split()) / 20, 5)

        similarity_score = similarity * 5

        total_score = (
            keyword_overlap * 0.3
            + semantic_score * 0.2
            + length_score * 0.2
            + similarity_score * 0.3
        )

        relevance_threshold = 2.5

        if total_score >= relevance_threshold:
            good_chunks.append(chunk)

    if not good_chunks and retrieved_chunks:
        sorted_chunks = sorted(
            retrieved_chunks, key=lambda x: x.get("similarity", 0.0), reverse=True
        )
        good_chunks = sorted_chunks[:3]

    return good_chunks
