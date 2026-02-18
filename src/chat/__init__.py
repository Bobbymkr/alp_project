"""
ALP Chat Module
RAG-based chat system with retrieval and generation.

This module provides the main ChatEngine class and utility functions
for the Retrieval-Augmented Generation pipeline.

Usage:
    from src.chat import ChatEngine, create_chat_engine
    from src.chat.prompts import build_prompt
    from src.chat.context import format_context
    from src.chat.retriever import Retriever
    from src.chat.generator import Generator
"""

from src.chat.prompts import (
    build_prompt,
    build_system_prompt,
    build_synthesis_prompt,
    CHAT_PROMPT_TEMPLATE,
    SYSTEM_PROMPT,
)

from src.chat.context import (
    format_context,
    format_response,
    extract_sources,
)

from src.chat.retriever import Retriever
from src.chat.generator import Generator

from src.chat_engine import ChatEngine, create_chat_engine

__all__ = [
    "ChatEngine",
    "create_chat_engine",
    "Retriever",
    "Generator",
    "build_prompt",
    "build_system_prompt",
    "build_synthesis_prompt",
    "CHAT_PROMPT_TEMPLATE",
    "SYSTEM_PROMPT",
    "format_context",
    "format_response",
    "extract_sources",
]
