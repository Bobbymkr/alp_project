"""
Chat Context Module
Context formatting for the RAG chat system.
"""

from typing import Any, Dict, List


def format_context(chunks: List[Dict[str, Any]]) -> str:
    """
    Format retrieved chunks into context string.

    Args:
        chunks: List of retrieved chunks with text and metadata

    Returns:
        Formatted context string
    """
    if not chunks:
        return "No relevant context found."

    context_parts = []

    for i, chunk in enumerate(chunks, 1):
        text = chunk.get("text", chunk.get("content", ""))
        metadata = chunk.get("metadata", {})

        source = metadata.get("filename", metadata.get("source", "Unknown"))
        page = metadata.get("page_number", metadata.get("page", "N/A"))

        context_parts.append(f"[Source {i}: {source}, Page {page}]\n{text}\n")

    return "\n".join(context_parts)


def format_response(answer: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Format the final response with answer and sources.

    Args:
        answer: Generated answer
        sources: List of source citations

    Returns:
        Formatted response dictionary
    """
    return {
        "answer": answer,
        "sources": sources,
        "timestamp": time.time(),
    }


def extract_sources(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Extract source citations from chunks.

    Args:
        chunks: List of retrieved chunks

    Returns:
        List of source citations
    """
    sources = []

    for chunk in chunks:
        metadata = chunk.get("metadata", {})

        source = {
            "file": metadata.get("filename", metadata.get("source", "Unknown")),
            "page": metadata.get("page_number", metadata.get("page", 0)),
            "relevance": chunk.get("distance", chunk.get("similarity", 0.0)),
        }

        sources.append(source)

    return sources


import time
