"""
Discovery package with lazy exports.

This keeps optional discovery dependencies such as podcast parsing from
breaking unrelated imports like ``resource_finder`` or policy checks.
"""

from importlib import import_module
from typing import Any

_EXPORT_MAP = {
    "DiscoveryClientBase": ("src.learning.discovery.base", "DiscoveryClientBase"),
    "DiscoveryError": ("src.learning.discovery.base", "DiscoveryError"),
    "RateLimitError": ("src.learning.discovery.base", "RateLimitError"),
    "DiscoveredResource": ("src.learning.discovery.base", "DiscoveredResource"),
    "ArxivClient": ("src.learning.discovery.arxiv_client", "ArxivClient"),
    "ArxivPaper": ("src.learning.discovery.arxiv_client", "ArxivPaper"),
    "YouTubeClient": ("src.learning.discovery.youtube_client", "YouTubeClient"),
    "YouTubeVideo": ("src.learning.discovery.youtube_client", "YouTubeVideo"),
    "PodcastClient": ("src.learning.discovery.podcast_client", "PodcastClient"),
    "PodcastEpisode": ("src.learning.discovery.podcast_client", "PodcastEpisode"),
    "PodcastFeed": ("src.learning.discovery.podcast_client", "PodcastFeed"),
    "ResourceFinder": ("src.learning.discovery.resource_finder", "ResourceFinder"),
}

__all__ = list(_EXPORT_MAP)


def __getattr__(name: str) -> Any:
    if name not in _EXPORT_MAP:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module_name, attribute_name = _EXPORT_MAP[name]
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(list(globals().keys()) + __all__)
