"""
ALP chat package exports.

This module keeps the public import surface stable while avoiding eager imports
that can create cycles between chat and retrieval components.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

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

_EXPORT_MAP = {
    "ChatEngine": ("src.chat_engine", "ChatEngine"),
    "create_chat_engine": ("src.chat_engine", "create_chat_engine"),
    "Retriever": ("src.chat.retriever", "Retriever"),
    "Generator": ("src.chat.generator", "Generator"),
    "build_prompt": ("src.chat.prompts", "build_prompt"),
    "build_system_prompt": ("src.chat.prompts", "build_system_prompt"),
    "build_synthesis_prompt": ("src.chat.prompts", "build_synthesis_prompt"),
    "CHAT_PROMPT_TEMPLATE": ("src.chat.prompts", "CHAT_PROMPT_TEMPLATE"),
    "SYSTEM_PROMPT": ("src.chat.prompts", "SYSTEM_PROMPT"),
    "format_context": ("src.chat.context", "format_context"),
    "format_response": ("src.chat.context", "format_response"),
    "extract_sources": ("src.chat.context", "extract_sources"),
}


def __getattr__(name: str) -> Any:
    """Resolve chat exports lazily to avoid package-level import cycles."""
    try:
        module_name, attr_name = _EXPORT_MAP[name]
    except KeyError as exc:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from exc

    module = import_module(module_name)
    value = getattr(module, attr_name)
    globals()[name] = value
    return value
