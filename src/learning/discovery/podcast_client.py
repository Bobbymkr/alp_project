"""
Podcast Discovery Client

Discovers podcast episodes from RSS feeds.

Features:
- Parse RSS feeds
- Search episodes by keyword
- Episode metadata retrieval
- Audio URL extraction

Usage:
    client = PodcastClient()
    feed = await client.parse_feed("https://example.com/podcast.rss")
    episodes = await client.search_episodes("https://example.com/podcast.rss", "machine learning")
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

import aiohttp
import feedparser

from .base import (
    DiscoveryClientBase,
    DiscoveredResource,
    NetworkError,
)
from src.source_taxonomy import ContentSourceType

logger = logging.getLogger(__name__)


@dataclass
class PodcastEpisode:
    """Represents a podcast episode."""

    id: str
    title: str
    description: str
    audio_url: str
    duration_seconds: Optional[int]
    published_date: Optional[datetime]
    episode_number: Optional[int]
    season_number: Optional[int]
    thumbnail_url: Optional[str]
    link: Optional[str]
    author: Optional[str]
    podcast_name: str
    podcast_url: str


@dataclass
class PodcastFeed:
    """Represents a podcast RSS feed."""

    title: str
    description: str
    feed_url: str
    website_url: Optional[str]
    thumbnail_url: Optional[str]
    author: Optional[str]
    language: Optional[str]
    episodes: List[PodcastEpisode]
    last_updated: Optional[datetime]


class PodcastClient(DiscoveryClientBase):
    """
    Client for podcast RSS feeds.

    Uses feedparser for RSS parsing (no API key required).
    Supports any standard podcast RSS/Atom feed.
    """

    def __init__(
        self,
        rate_limit: float = 1.0,  # 1 request per second
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        super().__init__(
            rate_limit=rate_limit, max_retries=max_retries, timeout=timeout
        )
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def source_type(self) -> str:
        return "podcast"

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    def _parse_duration(self, duration: str) -> Optional[int]:
        """Parse duration string to seconds."""
        if not duration:
            return None

        # Try HH:MM:SS format
        match = re.match(r"(\d+):(\d+):(\d+)", duration)
        if match:
            h, m, s = map(int, match.groups())
            return h * 3600 + m * 60 + s

        # Try MM:SS format
        match = re.match(r"(\d+):(\d+)", duration)
        if match:
            m, s = map(int, match.groups())
            return m * 60 + s

        # Try seconds only
        try:
            return int(duration)
        except ValueError:
            return None

    def _parse_datetime(self, date_str: str) -> Optional[datetime]:
        """Parse various date formats."""
        if not date_str:
            return None

        formats = [
            "%a, %d %b %Y %H:%M:%S %z",  # RFC 822
            "%a, %d %b %Y %H:%M:%S %Z",  # RFC 822 variant
            "%Y-%m-%dT%H:%M:%S%z",  # ISO 8601
            "%Y-%m-%dT%H:%M:%SZ",  # ISO 8601 UTC
            "%Y-%m-%d",  # Date only
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue

        return None

    def _extract_audio_url(self, enclosure: dict) -> Optional[str]:
        """Extract audio URL from enclosure tag."""
        if not enclosure:
            return None

        # Check type
        mime_type = enclosure.get("type", "")
        if "audio" not in mime_type and not enclosure.get("url", "").endswith(
            (".mp3", ".m4a", ".wav", ".ogg")
        ):
            return None

        return enclosure.get("url")

    def _generate_episode_id(self, feed_url: str, episode_guid: str) -> str:
        """Generate unique episode ID."""
        import hashlib

        # Create a short hash of feed URL + GUID
        combined = f"{feed_url}:{episode_guid}"
        hash_obj = hashlib.md5(combined.encode())
        return hash_obj.hexdigest()[:12]

    def _parse_feed(self, feed_url: str, content: str) -> PodcastFeed:
        """Parse RSS feed content into PodcastFeed."""
        parsed = feedparser.parse(content)

        if parsed.bozo and not parsed.entries:
            raise NetworkError(f"Failed to parse RSS feed: {feed_url}")

        feed = parsed.feed

        # Extract feed metadata
        title = feed.get("title", "Unknown Podcast")
        description = feed.get("description", "")

        # Get feed image
        thumbnail_url = None
        if hasattr(feed, "image") and feed.image:
            thumbnail_url = feed.image.get("href")
        elif hasattr(feed, "links"):
            for link in feed.links:
                if link.get("type", "").startswith("image"):
                    thumbnail_url = link.get("href")

        # Get website URL
        website_url = None
        if hasattr(feed, "links"):
            for link in feed.links:
                if link.get("type", "").startswith("text/html"):
                    website_url = link.get("href")
                    break

        # Extract author
        author = None
        if hasattr(feed, "author"):
            author = feed.author
        elif hasattr(feed, "authors") and feed.authors:
            author = feed.authors[0].get("name")

        # Parse episodes
        episodes = []
        for entry in parsed.entries[:50]:  # Limit to 50 episodes
            try:
                # Get audio URL
                audio_url = None
                if hasattr(entry, "enclosures"):
                    for enclosure in entry.enclosures:
                        audio_url = self._extract_audio_url(enclosure)
                        if audio_url:
                            break

                if not audio_url:
                    continue  # Skip non-audio entries

                # Get episode GUID
                episode_guid = entry.get("id", entry.get("link", str(len(episodes))))

                # Get title
                episode_title = entry.get("title", "Untitled Episode")

                # Get description
                description = ""
                if hasattr(entry, "summary"):
                    description = entry.summary
                elif hasattr(entry, "description"):
                    description = entry.description

                # Get published date
                published = None
                if hasattr(entry, "published"):
                    published = self._parse_datetime(entry.published)
                elif hasattr(entry, "updated"):
                    published = self._parse_datetime(entry.updated)

                # Get duration
                duration = None
                if hasattr(entry, "itunes_duration"):
                    duration = self._parse_duration(str(entry.itunes_duration))

                # Get episode/season numbers
                episode_num = None
                season_num = None
                if hasattr(entry, "episode"):
                    try:
                        episode_num = int(entry.episode)
                    except (ValueError, TypeError):
                        pass
                if hasattr(entry, "season"):
                    try:
                        season_num = int(entry.season)
                    except (ValueError, TypeError):
                        pass

                # Get thumbnail
                episode_thumbnail = None
                if hasattr(entry, "itunes_image"):
                    episode_thumbnail = entry.itiles_image.get("href")
                elif hasattr(entry, "image"):
                    episode_thumbnail = entry.image.get("href")

                # Get link
                link = entry.get("link")

                # Get author
                episode_author = None
                if hasattr(entry, "author"):
                    episode_author = entry.author

                episodes.append(
                    PodcastEpisode(
                        id=self._generate_episode_id(feed_url, episode_guid),
                        title=episode_title,
                        description=description[:500] if description else "",
                        audio_url=audio_url,
                        duration_seconds=duration,
                        published_date=published,
                        episode_number=episode_num,
                        season_number=season_num,
                        thumbnail_url=episode_thumbnail,
                        link=link,
                        author=episode_author,
                        podcast_name=title,
                        podcast_url=feed_url,
                    )
                )

            except Exception as e:
                logger.warning(f"Failed to parse episode: {e}")
                continue

        # Get last updated
        last_updated = None
        if hasattr(feed, "updated"):
            last_updated = self._parse_datetime(feed.updated)

        return PodcastFeed(
            title=title,
            description=description,
            feed_url=feed_url,
            website_url=website_url,
            thumbnail_url=thumbnail_url,
            author=author,
            language=feed.get("language"),
            episodes=episodes,
            last_updated=last_updated,
        )

    async def _fetch_feed(self, feed_url: str) -> str:
        """Fetch RSS feed content."""
        session = await self._get_session()

        headers = {
            "User-Agent": "ALP-Learning-Partner/1.0",
            "Accept": "application/rss+xml, application/xml, text/xml",
        }

        async def _fetch():
            async with session.get(feed_url, headers=headers) as response:
                if response.status != 200:
                    raise NetworkError(f"Failed to fetch feed: {response.status}")
                return await response.text()

        return await self._request_with_retry(_fetch)

    async def parse_feed(self, feed_url: str) -> PodcastFeed:
        """
        Parse a podcast RSS feed.

        Args:
            feed_url: RSS feed URL

        Returns:
            PodcastFeed object
        """
        logger.info(f"Parsing podcast feed: {feed_url}")

        content = await self._fetch_feed(feed_url)
        feed = self._parse_feed(feed_url, content)

        logger.info(f"Found {len(feed.episodes)} episodes in {feed.title}")
        return feed

    async def search_episodes(
        self,
        feed_url: str,
        query: str,
        max_results: int = 10,
    ) -> List[PodcastEpisode]:
        """
        Search episodes within a feed.

        Args:
            feed_url: RSS feed URL
            query: Search query
            max_results: Maximum results

        Returns:
            List of matching PodcastEpisode objects
        """
        feed = await self.parse_feed(feed_url)

        query_lower = query.lower()
        matching_episodes = []

        for episode in feed.episodes:
            # Search in title and description
            if (
                query_lower in episode.title.lower()
                or query_lower in episode.description.lower()
            ):
                matching_episodes.append(episode)

            if len(matching_episodes) >= max_results:
                break

        logger.info(f"Found {len(matching_episodes)} episodes matching '{query}'")
        return matching_episodes

    async def get_episode(
        self, feed_url: str, episode_id: str
    ) -> Optional[PodcastEpisode]:
        """
        Get a specific episode by ID.

        Args:
            feed_url: RSS feed URL
            episode_id: Episode ID

        Returns:
            PodcastEpisode or None if not found
        """
        feed = await self.parse_feed(feed_url)

        for episode in feed.episodes:
            if episode.id == episode_id:
                return episode

        return None

    def _episode_to_resource(
        self,
        episode: PodcastEpisode,
        goal_id: Optional[str] = None,
        relevance: float = 0.5,
    ) -> DiscoveredResource:
        """Convert PodcastEpisode to generic DiscoveredResource."""
        return DiscoveredResource(
            id=f"podcast:{episode.id}",
            source_type=ContentSourceType.AUDIO.value,
            title=f"{episode.podcast_name}: {episode.title}",
            url=episode.audio_url,
            author_or_channel=episode.author or episode.podcast_name,
            relevance_score=relevance,
            from_approved_source=False,
            published_date=episode.published_date,
            duration_seconds=episode.duration_seconds,
            description=episode.description,
            thumbnail_url=episode.thumbnail_url,
        )

    async def close(self) -> None:
        """Close the client."""
        await super().close()
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None


# Mock client for testing
class MockPodcastClient(PodcastClient):
    """Mock podcast client for testing."""

    def __init__(self, *args, **kwargs):
        # Skip parent init
        self._session = None
        self.max_retries = 0
        self.timeout = 30.0
        self.rate_limiter = None

    async def _fetch_feed(self, feed_url: str) -> str:
        """Return mock RSS feed."""
        return """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>Mock Podcast</title>
    <description>A mock podcast for testing</description>
    <itunes:author>Mock Author</itunes:author>
    <item>
      <title>Episode 1: Test Episode</title>
      <description>This is a test episode</description>
      <enclosure url="https://example.com/ep1.mp3" type="audio/mpeg" length="123456"/>
      <pubDate>Mon, 01 Jan 2024 12:00:00 +0000</pubDate>
      <itunes:duration>30:00</itunes:duration>
    </item>
  </channel>
</rss>"""


# Convenience function
async def search_podcast_episodes(
    feed_url: str,
    query: str,
    max_results: int = 10,
) -> List[DiscoveredResource]:
    """
    Convenience function to search podcast and return generic resources.

    Args:
        feed_url: RSS feed URL
        query: Search query
        max_results: Maximum results

    Returns:
        List of DiscoveredResource objects
    """
    async with PodcastClient() as client:
        episodes = await client.search_episodes(
            feed_url, query, max_results=max_results
        )
        return [client._episode_to_resource(e, relevance=0.7) for e in episodes]
