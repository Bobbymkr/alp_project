"""
YouTube Discovery Client

Discovers videos from YouTube using the YouTube Data API v3.

Features:
- Search videos by query
- Get videos from channel
- Get videos from playlist
- Extract video metadata
- Optional transcript extraction

Usage:
    client = YouTubeClient(api_key="your-api-key")
    videos = await client.search_videos("machine learning tutorial", max_results=10)
    videos = await client.get_channel_videos("UCxyz123", max_results=50)
"""

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import aiohttp

from .base import (
    DiscoveryClientBase,
    DiscoveredResource,
    NetworkError,
    RateLimitError,
)
from src.source_taxonomy import ContentSourceType

logger = logging.getLogger(__name__)


@dataclass
class YouTubeVideo:
    """Represents a YouTube video."""

    video_id: str
    title: str
    description: str
    channel_id: str
    channel_title: str
    published_at: datetime
    duration_seconds: Optional[int]
    view_count: Optional[int]
    like_count: Optional[int]
    thumbnail_url: str
    video_url: str
    category_id: Optional[str] = None
    tags: List[str] = None
    caption_available: bool = False

    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class YouTubeClient(DiscoveryClientBase):
    """
    Client for YouTube Data API v3.

    Requires an API key from Google Cloud Console.
    Free tier: 10,000 units/day (search costs 100 units).

    Alternative: Uses youtube-transcript-api for captions (free, no key needed).
    """

    BASE_URL = "https://www.googleapis.com/youtube/v3"

    def __init__(
        self,
        api_key: Optional[str] = None,
        rate_limit: float = 10.0,  # 10 requests/second max
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        super().__init__(
            rate_limit=rate_limit, max_retries=max_retries, timeout=timeout
        )
        self.api_key = api_key or os.environ.get("YOUTUBE_API_KEY", "")
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def source_type(self) -> str:
        return "youtube"

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def _make_request(
        self,
        endpoint: str,
        params: dict,
    ) -> dict:
        """Make authenticated request to YouTube API."""
        if not self.api_key:
            raise DiscoveryError(
                "YouTube API key required. Set YOUTUBE_API_KEY environment variable "
                "or pass api_key to constructor."
            )

        params["key"] = self.api_key
        url = f"{self.BASE_URL}/{endpoint}"

        session = await self._get_session()

        async def _fetch():
            async with session.get(url, params=params) as response:
                if response.status == 403:
                    error_data = await response.json()
                    if "quotaExceeded" in str(error_data):
                        raise RateLimitError("YouTube API quota exceeded")
                    raise DiscoveryError(f"YouTube API error: {error_data}")

                if response.status == 429:
                    retry_after = response.headers.get("Retry-After", "60")
                    raise RateLimitError(
                        "YouTube rate limit exceeded", retry_after=float(retry_after)
                    )

                if response.status != 200:
                    text = await response.text()
                    raise NetworkError(
                        f"YouTube API returned {response.status}: {text}"
                    )

                return await response.json()

        return await self._request_with_retry(_fetch)

    def _parse_duration(self, duration: str) -> Optional[int]:
        """Parse ISO 8601 duration to seconds."""
        if not duration:
            return None

        import re

        # Format: PT#H#M#S or PT#M#S or PT#S
        match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
        if not match:
            return None

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)

        return hours * 3600 + minutes * 60 + seconds

    def _parse_datetime(self, date_str: str) -> datetime:
        """Parse YouTube datetime string."""
        try:
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            try:
                return datetime.strptime(date_str[:10], "%Y-%m-%d")
            except ValueError:
                return datetime.now()

    def _video_from_search_result(self, item: dict) -> YouTubeVideo:
        """Convert search result item to YouTubeVideo."""
        snippet = item.get("snippet", {})
        content_details = item.get("contentDetails", {})
        statistics = item.get("statistics", {})

        video_id = item.get("id", {}).get("videoId", "")

        # Get highest resolution thumbnail
        thumbnails = snippet.get("thumbnails", {})
        thumbnail_url = ""
        if "maxres" in thumbnails:
            thumbnail_url = thumbnails["maxres"]["url"]
        elif "high" in thumbnails:
            thumbnail_url = thumbnails["high"]["url"]
        elif "medium" in thumbnails:
            thumbnail_url = thumbnails["medium"]["url"]

        return YouTubeVideo(
            video_id=video_id,
            title=snippet.get("title", "Untitled"),
            description=snippet.get("description", "")[:500],
            channel_id=snippet.get("channelId", ""),
            channel_title=snippet.get("channelTitle", "Unknown"),
            published_at=self._parse_datetime(snippet.get("publishedAt", "")),
            duration_seconds=self._parse_duration(content_details.get("duration")),
            view_count=int(statistics.get("viewCount", 0))
            if statistics.get("viewCount")
            else None,
            like_count=int(statistics.get("likeCount", 0))
            if statistics.get("likeCount")
            else None,
            thumbnail_url=thumbnail_url,
            video_url=f"https://www.youtube.com/watch?v={video_id}",
            category_id=snippet.get("categoryId"),
            tags=snippet.get("tags", []),
            caption_available=content_details.get("caption", "false") == "true",
        )

    def _video_from_search_response(self, response: dict) -> List[YouTubeVideo]:
        """Parse search response into video list."""
        videos = []

        for item in response.get("items", []):
            if item.get("id", {}).get("kind") == "youtube#video":
                try:
                    videos.append(self._video_from_search_result(item))
                except Exception as e:
                    logger.warning(f"Failed to parse video: {e}")
                    continue

        return videos

    async def search_videos(
        self,
        query: str,
        max_results: int = 20,
        relevance_language: Optional[str] = None,
        video_duration: Optional[str] = None,
    ) -> List[YouTubeVideo]:
        """
        Search for videos by query.

        Args:
            query: Search query
            max_results: Maximum results (max 50)
            relevance_language: Filter by language code (e.g., "en")
            video_duration: Filter by duration (short, medium, long)

        Returns:
            List of YouTubeVideo objects
        """
        if max_results > 50:
            max_results = 50

        params = {
            "part": "snippet,contentDetails,statistics",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "order": "relevance",
        }

        if relevance_language:
            params["relevanceLanguage"] = relevance_language

        if video_duration:
            params["videoDuration"] = video_duration

        logger.info(f"YouTube search: {query}")
        response = await self._make_request("search", params)
        videos = self._video_from_search_response(response)

        logger.info(f"YouTube found {len(videos)} videos for: {query}")
        return videos

    async def get_channel_videos(
        self,
        channel_id: str,
        max_results: int = 50,
    ) -> List[YouTubeVideo]:
        """
        Get recent videos from a channel.

        Args:
            channel_id: YouTube channel ID
            max_results: Maximum results (max 50)

        Returns:
            List of YouTubeVideo objects
        """
        if max_results > 50:
            max_results = 50

        params = {
            "part": "snippet,contentDetails,statistics",
            "channelId": channel_id,
            "maxResults": max_results,
            "order": "date",
        }

        logger.info(f"Getting videos from channel: {channel_id}")
        response = await self._make_request("search", params)
        videos = self._video_from_search_response(response)

        logger.info(f"Found {len(videos)} videos from channel {channel_id}")
        return videos

    async def get_playlist_videos(
        self,
        playlist_id: str,
        max_results: int = 50,
    ) -> List[YouTubeVideo]:
        """
        Get videos from a playlist.

        Args:
            playlist_id: YouTube playlist ID
            max_results: Maximum results (max 50)

        Returns:
            List of YouTubeVideo objects
        """
        if max_results > 50:
            max_results = 50

        videos = []
        next_page_token = None

        while len(videos) < max_results:
            params = {
                "part": "snippet,contentDetails",
                "playlistId": playlist_id,
                "maxResults": min(max_results, 50),
            }

            if next_page_token:
                params["pageToken"] = next_page_token

            logger.info(f"Getting playlist: {playlist_id}")
            response = await self._make_request("playlistItems", params)

            for item in response.get("items", []):
                snippet = item.get("snippet", {})
                resource_id = snippet.get("resourceId", {})

                if resource_id.get("kind") == "youtube#video":
                    video_id = resource_id.get("videoId", "")

                    thumbnails = snippet.get("thumbnails", {})
                    thumbnail_url = (
                        thumbnails.get("high", {}).get("url", "") if thumbnails else ""
                    )

                    videos.append(
                        YouTubeVideo(
                            video_id=video_id,
                            title=snippet.get("title", "Untitled"),
                            description=snippet.get("description", "")[:500],
                            channel_id=snippet.get("channelId", ""),
                            channel_title=snippet.get("channelTitle", "Unknown"),
                            published_at=self._parse_datetime(
                                snippet.get("publishedAt", "")
                            ),
                            duration_seconds=None,  # Need separate call
                            view_count=None,
                            like_count=None,
                            thumbnail_url=thumbnail_url,
                            video_url=f"https://www.youtube.com/watch?v={video_id}",
                        )
                    )

            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

        logger.info(f"Found {len(videos)} videos in playlist {playlist_id}")
        return videos[:max_results]

    async def get_video_details(self, video_id: str) -> Optional[YouTubeVideo]:
        """
        Get detailed information about a specific video.

        Args:
            video_id: YouTube video ID

        Returns:
            YouTubeVideo object or None if not found
        """
        params = {
            "part": "snippet,contentDetails,statistics",
            "id": video_id,
        }

        response = await self._make_request("videos", params)

        items = response.get("items", [])
        if not items:
            return None

        return self._video_from_search_result(items[0])

    def _video_to_resource(
        self,
        video: YouTubeVideo,
        goal_id: Optional[str] = None,
        relevance: float = 0.5,
    ) -> DiscoveredResource:
        """Convert YouTubeVideo to generic DiscoveredResource."""
        return DiscoveredResource(
            id=f"youtube:{video.video_id}",
            source_type=ContentSourceType.YOUTUBE.value,
            title=video.title,
            url=video.video_url,
            author_or_channel=video.channel_title,
            relevance_score=relevance,
            from_approved_source=False,
            published_date=video.published_at,
            duration_seconds=video.duration_seconds,
            description=video.description,
            thumbnail_url=video.thumbnail_url,
        )

    async def close(self) -> None:
        """Close the client."""
        await super().close()
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None


# Mock client for testing without API key
class MockYouTubeClient(YouTubeClient):
    """Mock YouTube client for testing."""

    def __init__(self, *args, **kwargs):
        # Skip parent init, no API key needed
        self._session = None
        self.api_key = ""
        self.max_retries = 0
        self.timeout = 30.0
        self.rate_limiter = None

    async def _make_request(self, endpoint: str, params: dict) -> dict:
        """Return mock data."""
        # Return mock search response
        return {
            "items": [
                {
                    "id": {"videoId": f"mock_{i}"},
                    "snippet": {
                        "title": f"Mock Video {i}",
                        "description": "This is a mock video for testing",
                        "channelId": "UCmock",
                        "channelTitle": "Mock Channel",
                        "publishedAt": "2024-01-01T00:00:00Z",
                        "thumbnails": {
                            "high": {"url": "https://example.com/thumb.jpg"}
                        },
                    },
                    "contentDetails": {
                        "duration": "PT10M30S",
                        "caption": "true",
                    },
                    "statistics": {
                        "viewCount": "1000",
                        "likeCount": "100",
                    },
                }
                for i in range(min(params.get("maxResults", 10), 5))
            ]
        }


# Convenience function
async def search_youtube_videos(
    query: str,
    api_key: Optional[str] = None,
    max_results: int = 20,
) -> List[DiscoveredResource]:
    """
    Convenience function to search YouTube and return generic resources.

    Args:
        query: Search query
        api_key: YouTube API key
        max_results: Maximum results

    Returns:
        List of DiscoveredResource objects
    """
    if not api_key:
        api_key = os.environ.get("YOUTUBE_API_KEY")

    async with YouTubeClient(api_key=api_key) as client:
        videos = await client.search_videos(query, max_results=max_results)
        return [client._video_to_resource(v, relevance=0.7) for v in videos]
