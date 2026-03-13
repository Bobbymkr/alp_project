"""
Queue Manager - Resource Approval Workflow

This module manages the resource approval queue:
- Add discovered resources to the queue
- Approve/reject resources
- Auto-approve from trusted sources
- Map resources to goals

The queue system enables user oversight while supporting
automatic approval for trusted sources (auto_learn).

Workflow:
    1. Discovery finds a resource
    2. Check if from approved source with auto_learn
    3. If yes -> auto-approve
    4. If no -> add to pending queue
    5. User reviews and approves/rejects
    6. Approved resources create processing jobs

Usage:
    from src.learning.queue_manager import QueueManager
    from src.learning.source_manager import SourceManager

    async with get_session() as session:
        queue = QueueManager(session, source_manager)

        # Discover a resource
        resource = await queue.discover_resource(
            source_type=SourceType.YOUTUBE_CHANNEL,
            title="Introduction to DeFi",
            url="https://youtube.com/watch?v=abc123",
            author_or_channel="Finematics",
            goal_ids=["goal-uuid-1"],
        )

        # Review pending resources
        pending = await queue.get_pending_resources()

        # Approve or reject
        await queue.approve_resource(resource.id)
        await queue.reject_resource(resource.id)
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Set
from uuid import UUID

from sqlalchemy import select, and_, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.learning.models import (
    DiscoveredResource,
    ResourceStatus,
    ResourceGoalMapping,
    ApprovedSource,
    SourceType,
    ProcessingJob,
    JobStatus,
    Goal,
    GoalStatus,
)

logger = logging.getLogger(__name__)


class QueueError(Exception):
    """Raised when queue operations fail."""

    pass


class QueueManager:
    """
    Manages the resource approval queue.

    Responsibilities:
    - Resource discovery and queueing
    - Approval/rejection workflow
    - Auto-approval from trusted sources
    - Resource-to-goal mapping
    - Processing job creation
    """

    def __init__(
        self,
        session: AsyncSession,
        source_manager: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the queue manager.

        Args:
            session: Database session
            source_manager: Optional SourceManager for auto-approval
            config: Optional configuration
        """
        self.session = session
        self.source_manager = source_manager
        self.config = config or {}

    async def discover_resource(
        self,
        source_type: SourceType,
        title: str,
        url: str,
        author_or_channel: str,
        goal_ids: List[str],
        description: Optional[str] = None,
        relevance_score: Optional[float] = None,
        matched_queries: Optional[List[str]] = None,
        source_identifier: Optional[str] = None,
    ) -> DiscoveredResource:
        """
        Discover a new resource and add to queue.

        If the resource is from an approved source with auto_learn=True,
        it will be automatically approved.

        Args:
            source_type: Type of source
            title: Resource title
            url: Unique URL
            author_or_channel: Author or channel name
            goal_ids: Goals this resource is relevant to
            description: Optional description
            relevance_score: Relevance score (0-1)
            matched_queries: Queries that matched this resource
            source_identifier: Identifier to check for approved source

        Returns:
            DiscoveredResource: The created resource
        """
        # Check for duplicate URL
        existing = await self._get_resource_by_url(url)
        if existing:
            logger.debug(f"Resource already exists: {url}")
            return existing

        # Check if from approved source
        approved_source = None
        from_approved = False
        auto_approve = False

        if self.source_manager and source_identifier:
            approved_source = await self.source_manager.get_source_for_resource(
                source_type, source_identifier
            )
            if approved_source:
                from_approved = True
                auto_approve = approved_source.auto_learn

        # Create resource
        resource = DiscoveredResource(
            source_type=source_type,
            title=title,
            url=url,
            author_or_channel=author_or_channel,
            description=description,
            relevance_score=relevance_score,
            matched_queries=matched_queries,
            from_approved_source=from_approved,
            approved_source_id=approved_source.id if approved_source else None,
            status=ResourceStatus.DISCOVERED,
        )

        self.session.add(resource)
        await self.session.flush()

        # Map to goals
        for goal_id in goal_ids:
            mapping = ResourceGoalMapping(
                resource_id=resource.id,
                goal_id=goal_id,
                relevance_to_goal=relevance_score,
            )
            self.session.add(mapping)

        await self.session.flush()

        # Auto-approve if applicable
        if auto_approve:
            await self._auto_approve(resource)
        else:
            resource.status = ResourceStatus.PENDING_APPROVAL
            await self.session.flush()

        status = "auto-approved" if auto_approve else "pending"
        logger.info(f"Discovered resource ({status}): {title[:50]}...")

        return resource

    async def _auto_approve(self, resource: DiscoveredResource):
        """Auto-approve a resource from a trusted source."""
        resource.approve(auto=True)
        await self.session.flush()
        logger.info(f"Auto-approved resource: {resource.title[:50]}...")

    async def _get_resource_by_url(self, url: str) -> Optional[DiscoveredResource]:
        """Get a resource by URL."""
        result = await self.session.execute(
            select(DiscoveredResource).where(DiscoveredResource.url == url)
        )
        return result.scalar_one_or_none()

    async def get_resource(self, resource_id: str) -> Optional[DiscoveredResource]:
        """
        Get a resource by ID.

        Args:
            resource_id: The resource's UUID

        Returns:
            DiscoveredResource if found, None otherwise
        """
        try:
            resource_uuid = UUID(resource_id)
        except ValueError:
            return None

        result = await self.session.execute(
            select(DiscoveredResource)
            .options(selectinload(DiscoveredResource.goal_mappings))
            .where(DiscoveredResource.id == str(resource_uuid))
        )
        return result.scalar_one_or_none()

    async def get_pending_resources(
        self,
        limit: int = 20,
        offset: int = 0,
        goal_id: Optional[str] = None,
    ) -> List[DiscoveredResource]:
        """
        Get resources pending approval.

        Args:
            limit: Maximum results
            offset: Pagination offset
            goal_id: Filter by goal

        Returns:
            List of pending resources
        """
        query = select(DiscoveredResource).where(
            DiscoveredResource.status == ResourceStatus.PENDING_APPROVAL
        )

        if goal_id:
            query = query.join(ResourceGoalMapping).where(
                ResourceGoalMapping.goal_id == goal_id
            )

        query = (
            query.order_by(
                DiscoveredResource.relevance_score.desc().nulls_last(),
                DiscoveredResource.created_at.asc(),
            )
            .limit(limit)
            .offset(offset)
        )

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_pending(self, goal_id: Optional[str] = None) -> int:
        """Count pending resources."""
        query = select(func.count(DiscoveredResource.id)).where(
            DiscoveredResource.status == ResourceStatus.PENDING_APPROVAL
        )

        if goal_id:
            query = query.join(ResourceGoalMapping).where(
                ResourceGoalMapping.goal_id == goal_id
            )

        result = await self.session.execute(query)
        return result.scalar() or 0

    async def approve_resource(
        self,
        resource_id: str,
        create_job: bool = True,
    ) -> Optional[DiscoveredResource]:
        """
        Approve a resource for processing.

        Args:
            resource_id: The resource's UUID
            create_job: Whether to create a processing job

        Returns:
            Updated resource if found, None otherwise
        """
        resource = await self.get_resource(resource_id)

        if not resource:
            return None

        if resource.status not in [
            ResourceStatus.PENDING_APPROVAL,
            ResourceStatus.DISCOVERED,
        ]:
            logger.warning(f"Cannot approve resource in state {resource.status}")
            return None

        resource.approve(auto=False)
        await self.session.flush()

        logger.info(f"Approved resource: {resource.title[:50]}...")

        # Create processing job if requested
        if create_job:
            await self._create_processing_jobs(resource)

        return resource

    async def reject_resource(
        self,
        resource_id: str,
        reason: Optional[str] = None,
    ) -> Optional[DiscoveredResource]:
        """
        Reject a resource.

        Args:
            resource_id: The resource's UUID
            reason: Optional rejection reason

        Returns:
            Updated resource if found, None otherwise
        """
        resource = await self.get_resource(resource_id)

        if not resource:
            return None

        if resource.status not in [
            ResourceStatus.PENDING_APPROVAL,
            ResourceStatus.DISCOVERED,
        ]:
            logger.warning(f"Cannot reject resource in state {resource.status}")
            return None

        resource.reject()
        await self.session.flush()

        logger.info(
            f"Rejected resource: {resource.title[:50]}... ({reason or 'no reason'})"
        )
        return resource

    async def approve_all_pending(
        self,
        goal_id: Optional[str] = None,
        min_relevance: Optional[float] = None,
    ) -> int:
        """
        Approve all pending resources (bulk operation).

        Args:
            goal_id: Optional filter by goal
            min_relevance: Minimum relevance score

        Returns:
            Number of resources approved
        """
        pending = await self.get_pending_resources(
            limit=1000,
            goal_id=goal_id,
        )

        approved = 0
        for resource in pending:
            if min_relevance and resource.relevance_score:
                if float(resource.relevance_score) < min_relevance:
                    continue

            await self.approve_resource(resource.id, create_job=True)
            approved += 1

        logger.info(f"Bulk approved {approved} resources")
        return approved

    async def reject_all_pending(
        self,
        goal_id: Optional[str] = None,
    ) -> int:
        """
        Reject all pending resources (bulk operation).

        Args:
            goal_id: Optional filter by goal

        Returns:
            Number of resources rejected
        """
        pending = await self.get_pending_resources(
            limit=1000,
            goal_id=goal_id,
        )

        rejected = 0
        for resource in pending:
            await self.reject_resource(resource.id)
            rejected += 1

        logger.info(f"Bulk rejected {rejected} resources")
        return rejected

    async def _create_processing_jobs(self, resource: DiscoveredResource):
        """Create processing jobs for an approved resource."""
        # Get associated goals
        result = await self.session.execute(
            select(ResourceGoalMapping.goal_id).where(
                ResourceGoalMapping.resource_id == resource.id
            )
        )
        goal_ids = [row[0] for row in result.fetchall()]

        for goal_id in goal_ids:
            # Check if job already exists
            existing = await self.session.execute(
                select(ProcessingJob).where(
                    and_(
                        ProcessingJob.resource_id == resource.id,
                        ProcessingJob.goal_id == goal_id,
                    )
                )
            )
            if existing.scalar_one_or_none():
                continue

            # Determine job type based on source
            job_type = self._determine_job_type(resource.source_type)

            job = ProcessingJob(
                resource_id=resource.id,
                goal_id=goal_id,
                status=JobStatus.QUEUED,
                job_type=job_type,
                priority=5,
            )

            self.session.add(job)

        await self.session.flush()
        logger.debug(f"Created processing jobs for resource {resource.id}")

    def _determine_job_type(self, source_type: SourceType) -> str:
        """Determine processing job type based on source."""
        audio_types = {
            SourceType.YOUTUBE_CHANNEL,
            SourceType.YOUTUBE_PLAYLIST,
            SourceType.PODCAST_RSS,
        }

        if source_type in audio_types:
            return "audio_transcription"
        elif (
            source_type == SourceType.ARXIV_CATEGORY
            or source_type == SourceType.ARXIV_AUTHOR
        ):
            return "pdf_extraction"
        else:
            return "text_extraction"

    async def get_approved_resources(
        self,
        goal_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[DiscoveredResource]:
        """
        Get approved resources awaiting processing.

        Args:
            goal_id: Optional filter by goal
            limit: Maximum results

        Returns:
            List of approved resources
        """
        query = select(DiscoveredResource).where(
            DiscoveredResource.status.in_(
                [
                    ResourceStatus.APPROVED,
                    ResourceStatus.AUTO_APPROVED,
                ]
            )
        )

        if goal_id:
            query = query.join(ResourceGoalMapping).where(
                ResourceGoalMapping.goal_id == goal_id
            )

        query = query.order_by(DiscoveredResource.approved_at.asc()).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_resources_for_goal(
        self,
        goal_id: str,
        status: Optional[ResourceStatus] = None,
        limit: int = 50,
    ) -> List[DiscoveredResource]:
        """
        Get all resources mapped to a goal.

        Args:
            goal_id: The goal's UUID
            status: Optional status filter
            limit: Maximum results

        Returns:
            List of resources
        """
        query = (
            select(DiscoveredResource)
            .join(
                ResourceGoalMapping,
                DiscoveredResource.id == ResourceGoalMapping.resource_id,
            )
            .where(ResourceGoalMapping.goal_id == goal_id)
        )

        if status:
            query = query.where(DiscoveredResource.status == status)

        query = query.limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_queue_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the resource queue.

        Returns:
            Dictionary with counts by status
        """
        stats = {
            "total": 0,
            "by_status": {},
            "from_approved_sources": 0,
            "pending_approval": 0,
        }

        result = await self.session.execute(
            select(
                DiscoveredResource.status, func.count(DiscoveredResource.id)
            ).group_by(DiscoveredResource.status)
        )

        for row in result:
            status = row[0].value if row[0] else "unknown"
            count = row[1]
            stats["by_status"][status] = count
            stats["total"] += count

            if status == "pending_approval":
                stats["pending_approval"] = count

        # Count from approved sources
        result = await self.session.execute(
            select(func.count(DiscoveredResource.id)).where(
                DiscoveredResource.from_approved_source == True
            )
        )
        stats["from_approved_sources"] = result.scalar() or 0

        return stats

    async def cleanup_old_rejected(
        self,
        days_old: int = 30,
    ) -> int:
        """
        Remove old rejected resources.

        Args:
            days_old: Remove resources rejected more than this many days ago

        Returns:
            Number of resources removed
        """
        cutoff = datetime.now(timezone.utc)
        cutoff = cutoff.replace(day=cutoff.day - days_old)

        result = await self.session.execute(
            select(DiscoveredResource).where(
                and_(
                    DiscoveredResource.status == ResourceStatus.REJECTED,
                    DiscoveredResource.created_at < cutoff,
                )
            )
        )

        resources = list(result.scalars().all())

        for resource in resources:
            await self.session.delete(resource)

        await self.session.flush()

        logger.info(f"Cleaned up {len(resources)} old rejected resources")
        return len(resources)
