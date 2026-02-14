"""
Core Retriever Utilities for ALP

Provides standalone retrieval utility functions used across the system.
The Retriever class (full implementation) lives in src/chat/retriever.py.
This module provides stateless utility functions only.

Canonical import path: from src.core import filter_retrieved_chunks
"""

from typing import Any, Dict, List


def filter_retrieved_chunks(question: str, retrieved_chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Filter retrieved chunks to find True Sources.

    Removes chunks below the relevance threshold and deduplicates
    by content hash to give the LLM a clean, high-signal context.

    Args:
        question: The user's original question (used for future keyword filtering)
        retrieved_chunks: List of chunk dicts with 'content', 'metadata', 'similarity'

    Returns:
        Filtered list of relevant chunks. May be empty if nothing passes threshold.
    """
    if not retrieved_chunks:
        return []

    SIMILARITY_THRESHOLD = 0.3  # Minimum cosine similarity to be considered a True Source
    MAX_CHUNKS = 8              # Cap to keep context window manageable

    seen_content_hashes = set()
    filtered = []

    for chunk in retrieved_chunks:
        # Similarity gate
        similarity = chunk.get("similarity", 0.0)
        if similarity < SIMILARITY_THRESHOLD:
            continue

        # Dedup by content fingerprint (first 200 chars)
        content = chunk.get("content", "")
        content_key = content[:200].strip().lower()
        if content_key in seen_content_hashes:
            continue
        seen_content_hashes.add(content_key)

        filtered.append(chunk)

        if len(filtered) >= MAX_CHUNKS:
            break

    return filtered
