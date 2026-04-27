"""
Resource Finder - Unified Discovery Orchestrator

Orchestrates all discovery clients to find resources for learning goals.

Workflow:
1. Receive goal with decomposition (search queries)
2. Check which source types are approved
3. Call appropriate clients for each source type
4. Deduplicate and filter results
5. Add to queue (auto-approve or pending approval)

Usage:
    finder = ResourceFinder(
        arxiv_client=ArxivClient(),
        youtube_client=YouTubeClient(api_key="..."),
        podcast_client=PodcastClient(),
        source_manager=source_manager,
    )

    resources = await finder.discover_for_goal(goal)
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.models import (
    Goal,
    GoalDecomposition,
    ApprovedSource,
    SourceType,
    DiscoveredResource as DBResource,
    ResourceStatus,
)
from src.runtime_policy import require_network_opt_in
from src.source_taxonomy import ContentSourceType

from .base import DiscoveredResource
from .arxiv_client import ArxivClient
from .youtube_client import YouTubeClient

try:
    from .podcast_client import PodcastClient
except ImportError:
    PodcastClient = Any  # type: ignore[assignment]

logger = logging.getLogger(__name__)


class ResourceFinder:
    """
    Unified resource discovery orchestrator.

    Coordinates arXiv, YouTube, and Podcast clients to find
    relevant resources for learning goals.
    """

    def __init__(
        self,
        session: AsyncSession,
        arxiv_client: Optional[ArxivClient] = None,
        youtube_client: Optional[YouTubeClient] = None,
        podcast_client: Optional[PodcastClient] = None,
        config: Optional[Dict] = None,
    ):
        """
        Initialize the resource finder.

        Args:
            session: Database session
            arxiv_client: Optional arXiv client (will create if None)
            youtube_client: Optional YouTube client (will create if None)
            podcast_client: Optional podcast client (will create if None)
            config: Optional configuration
        """
        self.session = session
        self.config = config or {}

        # Initialize clients
        self.arxiv_client = arxiv_client or ArxivClient()
        self.youtube_client = youtube_client
        self.podcast_client = podcast_client

        # Track discovered URLs for deduplication
        self._seen_urls: Set[str] = set()
        self._seen_titles: Set[str] = set()

    async def close(self) -> None:
        """Close all clients."""
        await self.arxiv_client.close()
        if self.youtube_client:
            await self.youtube_client.close()
        if self.podcast_client:
            await self.podcast_client.close()

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    def _normalize_title(self, title: str) -> str:
        """Normalize title for deduplication."""
        return title.lower().strip()

    def _is_duplicate(self, resource: DiscoveredResource) -> bool:
        """Check if resource is a duplicate."""
        # Check URL
        if resource.url in self._seen_urls:
            return True

        # Check normalized title
        normalized = self._normalize_title(resource.title)
        if normalized in self._seen_titles:
            return True

        return False

    def _mark_seen(self, resource: DiscoveredResource) -> None:
        """Mark resource as seen."""
        self._seen_urls.add(resource.url)
        self._seen_titles.add(self._normalize_title(resource.title))

    def _calculate_relevance(
        self,
        resource: DiscoveredResource,
        keywords: List[str],
    ) -> float:
        """Calculate relevance score based on keyword matching."""
        if not keywords:
            return 0.5

        title_lower = resource.title.lower()
        desc_lower = (resource.description or "").lower()

        matches = 0
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in title_lower:
                matches += 2  # Higher weight for title matches
            if keyword_lower in desc_lower:
                matches += 1

        # Normalize to 0-1 range
        max_possible = len(keywords) * 3
        return min(1.0, matches / max_possible) * 0.5 + 0.5  # Base 0.5

    async def discover_from_arxiv(
        self,
        queries: List[str],
        max_per_query: int = 10,
    ) -> List[DiscoveredResource]:
        """Discover resources from arXiv."""
        if not self.arxiv_client:
            logger.warning("ArXiv client not available")
            return []

        resources = []

        for query in queries:
            try:
                papers = await self.arxiv_client.search_by_query(
                    query, max_results=max_per_query
                )

                for paper in papers:
                    resource = DiscoveredResource(
                        id=f"arxiv:{paper.id}",
                        source_type=ContentSourceType.ARXIV.value,
                        title=paper.title,
                        url=paper.pdf_url or paper.arxiv_url,
                        author_or_channel=", ".join(paper.authors[:3]),
                        relevance_score=0.7,
                        from_approved_source=False,
                        published_date=paper.published,
                        description=paper.summary[:500] if paper.summary else None,
                    )

                    if not self._is_duplicate(resource):
                        self._mark_seen(resource)
                        resources.append(resource)

            except Exception as e:
                logger.error(f"ArXiv search failed for '{query}': {e}")
                continue

        return resources

    async def discover_from_youtube(
        self,
        queries: List[str],
        channels: List[str] = None,
        max_per_query: int = 10,
    ) -> List[DiscoveredResource]:
        """Discover resources from YouTube."""
        if not self.youtube_client:
            logger.warning("YouTube client not available (no API key)")
            return []

        resources = []

        # Search by queries
        for query in queries:
            try:
                videos = await self.youtube_client.search_videos(
                    query, max_results=max_per_query
                )

                for video in videos:
                    resource = DiscoveredResource(
                        id=f"youtube:{video.video_id}",
                        source_type=ContentSourceType.YOUTUBE.value,
                        title=video.title,
                        url=video.video_url,
                        author_or_channel=video.channel_title,
                        relevance_score=0.7,
                        from_approved_source=False,
                        published_date=video.published_at,
                        duration_seconds=video.duration_seconds,
                        description=video.description,
                        thumbnail_url=video.thumbnail_url,
                    )

                    if not self._is_duplicate(resource):
                        self._mark_seen(resource)
                        resources.append(resource)

            except Exception as e:
                logger.error(f"YouTube search failed for '{query}': {e}")
                continue

        # Search by channels
        if channels:
            for channel_id in channels:
                try:
                    videos = await self.youtube_client.get_channel_videos(
                        channel_id, max_results=max_per_query
                    )

                    for video in videos:
                        resource = DiscoveredResource(
                            id=f"youtube:{video.video_id}",
                            source_type=ContentSourceType.YOUTUBE.value,
                            title=video.title,
                            url=video.video_url,
                            author_or_channel=video.channel_title,
                            relevance_score=0.8,  # Higher for approved channels
                            from_approved_source=True,
                            published_date=video.published_at,
                            duration_seconds=video.duration_seconds,
                            description=video.description,
                            thumbnail_url=video.thumbnail_url,
                        )

                        if not self._is_duplicate(resource):
                            self._mark_seen(resource)
                            resources.append(resource)

                except Exception as e:
                    logger.error(
                        f"YouTube channel search failed for '{channel_id}': {e}"
                    )
                    continue

        return resources

    async def discover_from_podcasts(
        self,
        queries: List[str],
        feeds: List[str] = None,
        max_per_query: int = 5,
    ) -> List[DiscoveredResource]:
        """Discover resources from podcasts."""
        if not self.podcast_client:
            logger.warning("Podcast client not available")
            return []

        resources = []

        # Search within feeds
        if feeds:
            for feed_url in feeds:
                for query in queries:
                    try:
                        episodes = await self.podcast_client.search_episodes(
                            feed_url, query, max_results=max_per_query
                        )

                        for episode in episodes:
                            resource = DiscoveredResource(
                                id=f"podcast:{episode.id}",
                                source_type=ContentSourceType.AUDIO.value,
                                title=f"{episode.podcast_name}: {episode.title}",
                                url=episode.audio_url,
                                author_or_channel=episode.author
                                or episode.podcast_name,
                                relevance_score=0.7,
                                from_approved_source=False,
                                published_date=episode.published_date,
                                duration_seconds=episode.duration_seconds,
                                description=episode.description,
                                thumbnail_url=episode.thumbnail_url,
                            )

                            if not self._is_duplicate(resource):
                                self._mark_seen(resource)
                                resources.append(resource)

                    except Exception as e:
                        logger.error(f"Podcast search failed for '{feed_url}': {e}")
                        continue

        return resources

    async def discover_for_goal(
        self,
        goal: Goal,
        max_total: int = 50,
    ) -> List[DiscoveredResource]:
        """
        Discover resources for a learning goal.

        Args:
            goal: Goal with decomposition
            max_total: Maximum total resources to return

        Returns:
            List of discovered resources
        """
        require_network_opt_in(self.config, "Remote discovery")

        # Get decomposition
        decomposition = goal.decomposition
        if not decomposition:
            logger.warning(f"Goal {goal.id} has no decomposition")
            return []

        # Extract search queries
        queries = decomposition.search_queries or []
        if not queries:
            logger.warning(f"Goal {goal.id} has no search queries")
            return []

        # Get approved sources
        from sqlalchemy import select

        result = await self.session.execute(
            select(ApprovedSource).where(
                ApprovedSource.source_type.in_(
                    [
                        SourceType.ARXIV_CATEGORY,
                        SourceType.ARXIV_AUTHOR,
                        SourceType.YOUTUBE_CHANNEL,
                        SourceType.YOUTUBE_PLAYLIST,
                        SourceType.PODCAST_RSS,
                    ]
                )
            )
        )
        approved_sources = list(result.scalars().all())

        # Categorize sources
        arxiv_categories = []
        arxiv_authors = []
        youtube_channels = []
        podcast_feeds = []

        for source in approved_sources:
            if source.source_type == SourceType.ARXIV_CATEGORY:
                arxiv_categories.append(source.identifier)
            elif source.source_type == SourceType.ARXIV_AUTHOR:
                arxiv_authors.append(source.identifier)
            elif source.source_type == SourceType.YOUTUBE_CHANNEL:
                youtube_channels.append(source.identifier)
            elif source.source_type == SourceType.PODCAST_RSS:
                podcast_feeds.append(source.identifier)

        # Discover from each source type
        all_resources = []

        # ArXiv discovery
        if arxiv_categories or queries:
            arxiv_resources = await self.discover_from_arxiv(queries)
            all_resources.extend(arxiv_resources)

        # YouTube discovery
        if youtube_channels or queries:
            yt_resources = await self.discover_from_youtube(
                queries, channels=youtube_channels
            )
            all_resources.extend(yt_resources)

        # Podcast discovery
        if podcast_feeds or queries:
            podcast_resources = await self.discover_from_podcasts(
                queries, feeds=podcast_feeds
            )
            all_resources.extend(podcast_resources)

        # Calculate relevance scores
        keywords = queries[:10]  # Use first 10 queries for relevance
        for resource in all_resources:
            if resource.relevance_score == 0.7:  # Default, recalculate
                resource.relevance_score = self._calculate_relevance(resource, keywords)

        # Sort by relevance
        all_resources.sort(key=lambda r: r.relevance_score, reverse=True)

        # Limit total
        return all_resources[:max_total]

    async def discover_for_queries(
        self,
        queries: List[str],
        source_types: List[str] = None,
        max_per_source: int = 10,
        max_total: int = 50,
    ) -> List[DiscoveredResource]:
        """
        Discover resources for specific queries.

        Args:
            queries: List of search queries
            source_types: Filter by source types (e.g., ["arxiv", "youtube"])
            max_per_source: Maximum per source type
            max_total: Maximum total resources

        Returns:
            List of discovered resources
        """
        require_network_opt_in(self.config, "Remote discovery")

        source_types = source_types or ["arxiv", "youtube", "podcast"]

        all_resources = []

        if "arxiv" in source_types:
            arxiv_resources = await self.discover_from_arxiv(queries, max_per_source)
            all_resources.extend(arxiv_resources)

        if "youtube" in source_types:
            yt_resources = await self.discover_from_youtube(
                queries, max_per_query=max_per_source
            )
            all_resources.extend(yt_resources)

        if "podcast" in source_types:
            podcast_resources = await self.discover_from_podcasts(
                queries, max_per_query=max_per_source
            )
            all_resources.extend(podcast_resources)

        # Sort by relevance
        all_resources.sort(key=lambda r: r.relevance_score, reverse=True)

        return all_resources[:max_total]

    async def add_to_queue(
        self,
        resources: List[DiscoveredResource],
        goal_id: str,
    ) -> List[DBResource]:
        """
        Add discovered resources to the approval queue.

        Args:
            resources: List of discovered resources
            goal_id: Goal ID to associate resources with

        Returns:
            List of created DBResource objects
        """
        db_resources = []

        for resource in resources:
            # Determine initial status
            if resource.from_approved_source:
                status = ResourceStatus.AUTO_APPROVED
            else:
                status = ResourceStatus.DISCOVERED

            # Create DB resource
            db_resource = DBResource(
                source_type=resource.source_type,
                title=resource.title,
                url=resource.url,
                author_or_channel=resource.author_or_channel,
                relevance_score=resource.relevance_score,
                from_approved_source=resource.from_approved_source,
                approved_source_id=resource.approved_source_id,
                published_date=resource.published_date,
                duration_seconds=resource.duration_seconds,
                description=resource.description,
                thumbnail_url=resource.thumbnail_url,
                status=status,
            )

            self.session.add(db_resource)
            db_resources.append(db_resource)

        # Add goal mapping
        from src.learning.models import ResourceGoalMapping

        for db_resource in db_resources:
            mapping = ResourceGoalMapping(
                resource_id=db_resource.id,
                goal_id=goal_id,
                relevance_to_goal=db_resource.relevance_score,
            )
            self.session.add(mapping)

        await self.session.commit()

        logger.info(f"Added {len(db_resources)} resources to queue for goal {goal_id}")
        return db_resources


async def quick_discover(
    queries: List[str],
    source_types: List[str] = None,
    api_keys: Dict[str, str] = None,
) -> List[DiscoveredResource]:
    """
    Quick discovery without database session.

    Convenience function for testing.

    Args:
        queries: Search queries
        source_types: Source types to search
        api_keys: API keys (e.g., {"youtube": "api-key"})

    Returns:
        List of discovered resources
    """
    api_keys = api_keys or {}

    arxiv = ArxivClient()
    youtube = (
        YouTubeClient(api_key=api_keys.get("youtube"))
        if api_keys.get("youtube")
        else None
    )
    podcast = PodcastClient()

    finder = ResourceFinder(
        session=None,  # type: ignore
        arxiv_client=arxiv,
        youtube_client=youtube,
        podcast_client=podcast,
    )

    try:
        resources = await finder.discover_for_queries(queries, source_types)
        return resources
    finally:
        await finder.close()
