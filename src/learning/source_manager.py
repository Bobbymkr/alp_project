"""
Source Manager - Approved Source Management

This module manages approved content sources:
- Add/remove approved sources
- Track trust scores
- Manage auto-learn settings
- Track crawling status

Approved sources with auto_learn=True will have their resources
automatically approved without user intervention.

Supported Source Types:
- arxiv_category: arXiv categories (e.g., "cs.AI", "q-fin")
- arxiv_author: Specific arXiv authors
- youtube_channel: YouTube channel IDs
- youtube_playlist: YouTube playlist IDs
- podcast_rss: Podcast RSS feed URLs
- blog_rss: Blog RSS feed URLs
- web_domain: Trusted web domains
- manual_upload: User-uploaded content

Usage:
    from src.learning.source_manager import SourceManager

    async with get_session() as session:
        manager = SourceManager(session)

        source = await manager.add_source(
            source_type=SourceType.YOUTUBE_CHANNEL,
            identifier="UCabcd123",
            name="Finematics",
            auto_learn=True,
            domains=["finance"],
            trust_score=0.9
        )

        sources = await manager.list_sources()
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, and_, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.models import ApprovedSource, SourceType, DiscoveredResource

logger = logging.getLogger(__name__)


class SourceValidationError(Exception):
    """Raised when source validation fails."""

    pass


class SourceManager:
    """
    Manages approved content sources.

    Responsibilities:
    - CRUD operations for sources
    - Trust score management
    - Auto-learn configuration
    - Crawling status tracking
    """

    VALID_DOMAINS = {"technology", "finance", "health", "business"}

    def __init__(
        self,
        session: AsyncSession,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the source manager.

        Args:
            session: Database session
            config: Optional configuration
        """
        self.session = session
        self.config = config or {}

    async def add_source(
        self,
        source_type: SourceType,
        identifier: str,
        name: str,
        auto_learn: bool = True,
        domains: Optional[List[str]] = None,
        trust_score: float = 0.8,
    ) -> ApprovedSource:
        """
        Add a new approved source.

        Args:
            source_type: Type of source (youtube, arxiv, podcast, etc.)
            identifier: Unique identifier (channel ID, RSS URL, category, etc.)
            name: Human-readable name
            auto_learn: Whether to auto-approve resources from this source
            domains: Relevant domains
            trust_score: Trust score (0.0 to 1.0)

        Returns:
            ApprovedSource: The created source

        Raises:
            SourceValidationError: If validation fails
        """
        if not identifier or not identifier.strip():
            raise SourceValidationError("Identifier is required")

        if not name or not name.strip():
            raise SourceValidationError("Name is required")

        if trust_score < 0 or trust_score > 1:
            raise SourceValidationError("Trust score must be between 0 and 1")

        if domains:
            invalid = set(domains) - self.VALID_DOMAINS
            if invalid:
                raise SourceValidationError(f"Invalid domains: {invalid}")

        # Check for duplicate
        existing = await self.get_source_by_identifier(source_type, identifier)
        if existing:
            raise SourceValidationError(
                f"Source already exists: {source_type.value} - {identifier}"
            )

        source = ApprovedSource(
            source_type=source_type,
            identifier=identifier.strip(),
            name=name.strip(),
            auto_learn=auto_learn,
            domains=domains or [],
            trust_score=trust_score,
        )

        self.session.add(source)
        await self.session.flush()

        logger.info(f"Added source: {name} ({source_type.value})")
        return source

    async def get_source(self, source_id: str) -> Optional[ApprovedSource]:
        """
        Get a source by ID.

        Args:
            source_id: The source's UUID

        Returns:
            ApprovedSource if found, None otherwise
        """
        try:
            source_uuid = UUID(source_id)
        except ValueError:
            return None

        result = await self.session.execute(
            select(ApprovedSource).where(ApprovedSource.id == str(source_uuid))
        )
        return result.scalar_one_or_none()

    async def get_source_by_identifier(
        self,
        source_type: SourceType,
        identifier: str,
    ) -> Optional[ApprovedSource]:
        """
        Get a source by type and identifier.

        Args:
            source_type: Type of source
            identifier: Unique identifier

        Returns:
            ApprovedSource if found, None otherwise
        """
        result = await self.session.execute(
            select(ApprovedSource).where(
                and_(
                    ApprovedSource.source_type == source_type,
                    ApprovedSource.identifier == identifier,
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_sources(
        self,
        source_type: Optional[SourceType] = None,
        auto_learn_only: bool = False,
        limit: int = 100,
    ) -> List[ApprovedSource]:
        """
        List approved sources with optional filtering.

        Args:
            source_type: Filter by source type
            auto_learn_only: Only return sources with auto_learn=True
            limit: Maximum results

        Returns:
            List of approved sources
        """
        query = select(ApprovedSource)

        if source_type:
            query = query.where(ApprovedSource.source_type == source_type)

        if auto_learn_only:
            query = query.where(ApprovedSource.auto_learn == True)

        query = query.order_by(ApprovedSource.created_at.desc()).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update_source(
        self,
        source_id: str,
        name: Optional[str] = None,
        auto_learn: Optional[bool] = None,
        trust_score: Optional[float] = None,
        domains: Optional[List[str]] = None,
    ) -> Optional[ApprovedSource]:
        """
        Update a source's properties.

        Args:
            source_id: The source's UUID
            name: New name
            auto_learn: New auto_learn setting
            trust_score: New trust score
            domains: New domains list

        Returns:
            Updated source if found, None otherwise
        """
        source = await self.get_source(source_id)

        if not source:
            return None

        if name is not None:
            source.name = name.strip()  # type: ignore

        if auto_learn is not None:
            source.auto_learn = auto_learn  # type: ignore

        if trust_score is not None:
            if trust_score < 0 or trust_score > 1:
                raise SourceValidationError("Trust score must be between 0 and 1")
            source.trust_score = trust_score  # type: ignore

        if domains is not None:
            invalid = set(domains) - self.VALID_DOMAINS
            if invalid:
                raise SourceValidationError(f"Invalid domains: {invalid}")
            source.domains = domains  # type: ignore

        await self.session.flush()
        logger.info(f"Updated source {source_id}")

        return source

    async def update_trust_score(
        self,
        source_id: str,
        adjustment: float,
    ) -> Optional[ApprovedSource]:
        """
        Adjust a source's trust score.

        Use this to reward/penalize sources based on content quality.

        Args:
            source_id: The source's UUID
            adjustment: Amount to adjust (-1.0 to 1.0)

        Returns:
            Updated source if found, None otherwise
        """
        source = await self.get_source(source_id)

        if not source:
            return None

        new_score = float(source.trust_score) + adjustment
        new_score = max(0.0, min(1.0, new_score))

        source.trust_score = new_score  # type: ignore
        await self.session.flush()

        logger.info(
            f"Adjusted trust score for {source_id}: {adjustment:+.2f} -> {new_score:.2f}"
        )
        return source

    async def remove_source(self, source_id: str) -> bool:
        """
        Remove an approved source.

        Note: This does NOT affect resources already discovered from this source.

        Args:
            source_id: The source's UUID

        Returns:
            True if removed, False if not found
        """
        source = await self.get_source(source_id)

        if not source:
            return False

        await self.session.delete(source)
        await self.session.flush()

        logger.info(f"Removed source {source_id}")
        return True

    async def record_crawl(
        self,
        source_id: str,
        success: bool = True,
    ) -> Optional[ApprovedSource]:
        """
        Record a crawl attempt for a source.

        Updates last_crawled_at and manages error count.

        Args:
            source_id: The source's UUID
            success: Whether the crawl succeeded

        Returns:
            Updated source if found, None otherwise
        """
        source = await self.get_source(source_id)

        if not source:
            return None

        source.last_crawled_at = datetime.now(timezone.utc)  # type: ignore

        if success:
            source.crawl_error_count = 0  # type: ignore
        else:
            source.crawl_error_count = (source.crawl_error_count or 0) + 1  # type: ignore

        await self.session.flush()
        return source

    async def get_sources_for_crawling(
        self,
        source_type: Optional[SourceType] = None,
        min_hours_since_crawl: int = 24,
        max_errors: int = 3,
    ) -> List[ApprovedSource]:
        """
        Get sources that should be crawled.

        Returns sources that:
        - Haven't been crawled recently
        - Haven't exceeded error threshold

        Args:
            source_type: Optional filter by type
            min_hours_since_crawl: Minimum hours since last crawl
            max_errors: Maximum consecutive errors allowed

        Returns:
            List of sources to crawl
        """
        cutoff = datetime.now(timezone.utc)
        cutoff = cutoff.replace(hour=cutoff.hour - (min_hours_since_crawl // 24))

        query = select(ApprovedSource).where(
            and_(
                ApprovedSource.auto_learn == True,
                ApprovedSource.crawl_error_count <= max_errors,
            )
        )

        # Sources that have never been crawled or were crawled long ago
        query = query.where(
            (ApprovedSource.last_crawled_at.is_(None))
            | (ApprovedSource.last_crawled_at < cutoff)
        )

        if source_type:
            query = query.where(ApprovedSource.source_type == source_type)

        query = query.order_by(ApprovedSource.last_crawled_at.asc().nulls_first())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_source_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about approved sources.

        Returns:
            Dictionary with counts by type and auto_learn status
        """
        stats: Dict[str, Any] = {
            "total": 0,
            "by_type": {},
            "auto_learn_enabled": 0,
            "high_trust": 0,  # trust_score >= 0.9
        }

        sources = await self.list_sources(limit=1000)
        stats["total"] = len(sources)

        for source in sources:
            # Count by type
            type_key = source.source_type.value if source.source_type else "unknown"
            stats["by_type"][type_key] = stats["by_type"].get(type_key, 0) + 1

            # Count auto_learn
            if source.auto_learn:
                stats["auto_learn_enabled"] += 1

            # Count high trust
            if source.trust_score and float(source.trust_score) >= 0.9:
                stats["high_trust"] += 1

        return stats

    async def is_approved(
        self,
        source_type: SourceType,
        identifier: str,
    ) -> bool:
        """
        Check if a source is approved.

        Args:
            source_type: Type of source
            identifier: Unique identifier

        Returns:
            True if approved, False otherwise
        """
        source = await self.get_source_by_identifier(source_type, identifier)
        return source is not None

    async def should_auto_approve(
        self,
        source_type: SourceType,
        identifier: str,
    ) -> bool:
        """
        Check if resources from this source should be auto-approved.

        Args:
            source_type: Type of source
            identifier: Unique identifier

        Returns:
            True if auto-learn is enabled for this source
        """
        source = await self.get_source_by_identifier(source_type, identifier)

        if not source:
            return False

        return bool(source.auto_learn)

    async def get_source_for_resource(
        self,
        source_type: SourceType,
        identifier: str,
    ) -> Optional[ApprovedSource]:
        """
        Get the approved source for a resource's origin.

        This is used when discovering resources to:
        1. Mark them as from_approved_source
        2. Get trust score
        3. Check auto_learn status

        Args:
            source_type: Type of source
            identifier: Unique identifier (channel ID, domain, etc.)

        Returns:
            ApprovedSource if found and approved, None otherwise
        """
        return await self.get_source_by_identifier(source_type, identifier)

    async def reset_error_counts(self) -> int:
        """
        Reset all crawl error counts.

        Use this after fixing connectivity issues.

        Returns:
            Number of sources updated
        """
        result = await self.session.execute(
            update(ApprovedSource)
            .values(crawl_error_count=0)
            .where(ApprovedSource.crawl_error_count > 0)
        )

        count = getattr(result, "rowcount", 0)
        logger.info(f"Reset error counts for {count} sources")
        return count
