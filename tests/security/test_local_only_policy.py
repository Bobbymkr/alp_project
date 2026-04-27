import asyncio

from src.chat.ollama_client import OllamaClient
from src.learning.discovery.resource_finder import ResourceFinder
from src.runtime_policy import (
    LocalOnlyPolicyError,
    require_local_url,
)


def test_require_local_url_allows_loopback() -> None:
    require_local_url(
        {"privacy": {"local_only_mode": True}},
        "http://localhost:11434",
        "LLM endpoint",
    )


def test_require_local_url_blocks_remote_host() -> None:
    try:
        require_local_url(
            {"privacy": {"local_only_mode": True}},
            "https://example.com",
            "LLM endpoint",
        )
    except LocalOnlyPolicyError:
        return
    raise AssertionError("Expected LocalOnlyPolicyError for remote host")


def test_ollama_client_blocks_remote_base_url_in_local_only_mode() -> None:
    try:
        OllamaClient(
            base_url="https://example.com",
            local_only_mode=True,
        )
    except LocalOnlyPolicyError:
        return
    raise AssertionError("Expected LocalOnlyPolicyError for remote Ollama endpoint")


def test_resource_finder_blocks_remote_discovery_in_local_only_mode() -> None:
    finder = ResourceFinder(
        session=None,
        config={"privacy": {"local_only_mode": True}},
    )

    async def _run() -> None:
        await finder.discover_for_queries(["private ai research"])

    try:
        asyncio.run(_run())
    except LocalOnlyPolicyError:
        return
    raise AssertionError("Expected LocalOnlyPolicyError for remote discovery")
