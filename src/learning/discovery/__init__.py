"""
Discovery Module - Resource Discovery from External APIs

This module provides clients for discovering learning resources from:
- arXiv: Academic papers
- YouTube: Video content
- Podcasts: RSS-based audio content

Usage:
    from src.learning.discovery import ArxivClient, YouTubeClient, PodcastClient

    arxiv = ArxivClient()
    papers = await arxiv.search_by_category("cs.AI", max_results=10)
"""

from .base import (
    DiscoveryClientBase,
    DiscoveryError,
    RateLimitError,
    DiscoveredResource,
)
from .arxiv_client import ArxivClient, ArxivPaper
from .youtube_client import YouTubeClient, YouTubeVideo
from .podcast_client import PodcastClient, PodcastEpisode, PodcastFeed
from .resource_finder import ResourceFinder

__all__ = [
    "DiscoveryClientBase",
    "DiscoveryError",
    "RateLimitError",
    "DiscoveredResource",
    "ArxivClient",
    "ArxivPaper",
    "YouTubeClient",
    "YouTubeVideo",
    "PodcastClient",
    "PodcastEpisode",
    "PodcastFeed",
    "ResourceFinder",
]
