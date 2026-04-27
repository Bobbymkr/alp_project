"""
Shared source taxonomy for ALP.

This module separates two concepts that were previously both called
``SourceType`` in different parts of the codebase:

- ``DiscoverySourceType``: where a learning resource came from
- ``ContentSourceType``: what kind of content/media the resource is
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class ContentSourceType(str, Enum):
    """Media/content classification used by perspective and confidence logic."""

    ARXIV = "arxiv"
    YOUTUBE = "youtube"
    YOUTUBE_VERIFIED = "youtube_verified"
    PDF = "pdf"
    PDF_ACADEMIC = "pdf_academic"
    WEB = "web"
    CODE = "code"
    AUDIO = "audio"
    VIDEO = "video"
    UNKNOWN = "unknown"


class DiscoverySourceType(str, Enum):
    """Origin classification used by the learning discovery and approval flow."""

    ARXIV_CATEGORY = "arxiv_category"
    ARXIV_AUTHOR = "arxiv_author"
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_PLAYLIST = "youtube_playlist"
    PODCAST_RSS = "podcast_rss"
    BLOG_RSS = "blog_rss"
    WEB_DOMAIN = "web_domain"
    MANUAL_UPLOAD = "manual_upload"


DISCOVERY_TO_CONTENT_SOURCE: dict[DiscoverySourceType, ContentSourceType] = {
    DiscoverySourceType.ARXIV_CATEGORY: ContentSourceType.ARXIV,
    DiscoverySourceType.ARXIV_AUTHOR: ContentSourceType.ARXIV,
    DiscoverySourceType.YOUTUBE_CHANNEL: ContentSourceType.YOUTUBE,
    DiscoverySourceType.YOUTUBE_PLAYLIST: ContentSourceType.YOUTUBE,
    DiscoverySourceType.PODCAST_RSS: ContentSourceType.AUDIO,
    DiscoverySourceType.BLOG_RSS: ContentSourceType.WEB,
    DiscoverySourceType.WEB_DOMAIN: ContentSourceType.WEB,
    DiscoverySourceType.MANUAL_UPLOAD: ContentSourceType.UNKNOWN,
}


DISCOVERY_TO_EXTRACTION_KIND: dict[DiscoverySourceType, str] = {
    DiscoverySourceType.ARXIV_CATEGORY: "pdf",
    DiscoverySourceType.ARXIV_AUTHOR: "pdf",
    DiscoverySourceType.YOUTUBE_CHANNEL: "video",
    DiscoverySourceType.YOUTUBE_PLAYLIST: "video",
    DiscoverySourceType.PODCAST_RSS: "audio",
    DiscoverySourceType.BLOG_RSS: "web",
    DiscoverySourceType.WEB_DOMAIN: "web",
    DiscoverySourceType.MANUAL_UPLOAD: "auto",
}


def normalize_discovery_source_type(
    source_type: DiscoverySourceType | str,
) -> DiscoverySourceType | None:
    """Normalize a discovery source type string to the canonical enum."""
    if isinstance(source_type, DiscoverySourceType):
        return source_type
    try:
        return DiscoverySourceType(str(source_type))
    except ValueError:
        return None


def normalize_content_source_type(
    source_type: ContentSourceType | str,
) -> ContentSourceType:
    """Normalize a content source type string to the canonical enum."""
    if isinstance(source_type, ContentSourceType):
        return source_type
    try:
        return ContentSourceType(str(source_type))
    except ValueError:
        return ContentSourceType.UNKNOWN


def map_discovery_to_content_source(
    source_type: DiscoverySourceType | str,
) -> ContentSourceType:
    """Map a discovery origin to the content/media type it produces."""
    normalized = normalize_discovery_source_type(source_type)
    if normalized is None:
        return ContentSourceType.UNKNOWN
    return DISCOVERY_TO_CONTENT_SOURCE.get(normalized, ContentSourceType.UNKNOWN)


def get_extraction_kind_for_discovery_source(
    source_type: DiscoverySourceType | str,
) -> str:
    """Return the extraction pipeline kind used for a discovery source."""
    normalized = normalize_discovery_source_type(source_type)
    if normalized is None:
        return "auto"
    return DISCOVERY_TO_EXTRACTION_KIND.get(normalized, "auto")


def detect_content_source_type(
    source_path: str,
    metadata: dict[str, Any] | None = None,
) -> ContentSourceType:
    """Infer the content/media type from a path/URL and optional metadata."""
    if metadata:
        explicit_type = metadata.get("source_type", "")
        if explicit_type:
            return normalize_content_source_type(str(explicit_type))

    path_lower = source_path.lower()

    if "arxiv.org" in path_lower:
        return ContentSourceType.ARXIV
    if "youtube.com" in path_lower or "youtu.be" in path_lower:
        if metadata and metadata.get("channel_verified"):
            return ContentSourceType.YOUTUBE_VERIFIED
        return ContentSourceType.YOUTUBE
    if path_lower.endswith(".pdf"):
        if metadata and metadata.get("publisher_type") == "academic":
            return ContentSourceType.PDF_ACADEMIC
        return ContentSourceType.PDF
    if path_lower.startswith(("http://", "https://")):
        return ContentSourceType.WEB
    if any(path_lower.endswith(ext) for ext in [".mp3", ".wav", ".m4a", ".flac"]):
        return ContentSourceType.AUDIO
    if any(path_lower.endswith(ext) for ext in [".mp4", ".avi", ".mkv", ".mov"]):
        return ContentSourceType.VIDEO
    if any(
        path_lower.endswith(ext)
        for ext in [".py", ".js", ".ts", ".java", ".rs", ".go", ".cpp", ".c"]
    ):
        return ContentSourceType.CODE

    return ContentSourceType.UNKNOWN
