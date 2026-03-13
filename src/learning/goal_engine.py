"""
Goal Engine - Core Goal Management for ALP Learning Module

This module implements the state machine for learning goals:
- Create goals with deadlines
- Decompose goals via LLM into sub-topics and search queries
- Track progress as resources are consumed
- Manage state transitions (active -> paused -> completed/failed)
- Check deadlines and auto-fail overdue goals

State Machine:
    ┌─────────┐
    │ active  │◄──────────────────────┐
    └────┬────┘                       │
         │                            │
    ┌────▼────┐                       │
    │ paused  │───────────────────────┘
    └────┬────┘
         │
    ┌────▼────────────────────┐
    │ completed │ failed │
    └─────────────────────────┘

Usage:
    from src.learning.goal_engine import GoalEngine
    from src.learning.database import get_session

    async with get_session() as session:
        engine = GoalEngine(session)

        goal = await engine.create_goal(
            description="Master DeFi yield strategies",
            deadline=datetime.now() + timedelta(days=30),
            domains=["finance"]
        )

        await engine.pause_goal(goal.id)
        await engine.resume_goal(goal.id)
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Callable
from uuid import UUID

from sqlalchemy import select, and_, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.learning.models import (
    Goal,
    GoalStatus,
    GoalDecomposition,
    DiscoveredResource,
    ResourceStatus,
    LearnedResource,
)

logger = logging.getLogger(__name__)


class GoalValidationError(Exception):
    """Raised when goal validation fails."""

    pass


class GoalStateError(Exception):
    """Raised when an invalid state transition is attempted."""

    pass


class GoalEngine:
    """
    Goal management engine with state machine logic.

    Responsibilities:
    - CRUD operations for goals
    - State transitions with validation
    - Progress tracking
    - Deadline monitoring
    - Insight aggregation

    Thread Safety:
    - Uses database transactions for consistency
    - No shared mutable state
    """

    VALID_DOMAINS = {"technology", "finance", "health", "business"}

    def __init__(
        self,
        session: AsyncSession,
        decomposer: Optional["GoalDecomposer"] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the goal engine.

        Args:
            session: Database session
            decomposer: Optional goal decomposer (injected dependency)
            config: Optional configuration dictionary
        """
        self.session = session
        self.decomposer = decomposer
        self.config = config or {}
        self._hooks: Dict[str, List[Callable]] = {
            "on_create": [],
            "on_complete": [],
            "on_fail": [],
            "on_pause": [],
            "on_resume": [],
        }

    def add_hook(self, event: str, callback: Callable):
        """Add a callback hook for lifecycle events."""
        if event in self._hooks:
            self._hooks[event].append(callback)

    async def _run_hooks(self, event: str, goal: Goal):
        """Run all hooks for an event."""
        for callback in self._hooks.get(event, []):
            try:
                if callable(callback):
                    result = callback(goal)
                    if hasattr(result, "__await__"):
                        await result
            except Exception as e:
                logger.warning(f"Hook {event} failed: {e}")

    async def create_goal(
        self,
        description: str,
        deadline: datetime,
        domains: List[str],
        auto_decompose: bool = True,
    ) -> Goal:
        """
        Create a new learning goal.

        Args:
            description: What you want to learn
            deadline: When you want to learn it by
            domains: Relevant domains (technology, finance, health, business)
            auto_decompose: Whether to automatically decompose via LLM

        Returns:
            Goal: The created goal

        Raises:
            GoalValidationError: If validation fails
        """
        if not description or len(description.strip()) < 10:
            raise GoalValidationError("Description must be at least 10 characters")

        if deadline <= datetime.now(timezone.utc):
            raise GoalValidationError("Deadline must be in the future")

        if not domains:
            raise GoalValidationError("At least one domain is required")

        invalid_domains = set(domains) - self.VALID_DOMAINS
        if invalid_domains:
            raise GoalValidationError(
                f"Invalid domains: {invalid_domains}. Valid: {self.VALID_DOMAINS}"
            )

        goal = Goal(
            description=description.strip(),
            deadline=deadline,
            status=GoalStatus.ACTIVE,
            domains=list(domains),
        )

        self.session.add(goal)
        await self.session.flush()

        logger.info(f"Created goal {goal.id}: {description[:50]}...")

        if auto_decompose and self.decomposer:
            try:
                decomposition = await self.decomposer.decompose(goal)
                self.session.add(decomposition)
                await self.session.flush()

                goal.resources_total = decomposition.estimated_resources or 10
                logger.info(
                    f"Decomposed goal {goal.id}: {len(decomposition.sub_topics)} sub-topics"
                )
            except Exception as e:
                logger.warning(f"Failed to decompose goal {goal.id}: {e}")

        await self._run_hooks("on_create", goal)

        return goal

    async def get_goal(self, goal_id: str) -> Optional[Goal]:
        """
        Get a goal by ID.

        Args:
            goal_id: The goal's UUID as string

        Returns:
            Goal if found, None otherwise
        """
        try:
            goal_uuid = UUID(goal_id)
        except ValueError:
            return None

        result = await self.session.execute(
            select(Goal)
            .options(selectinload(Goal.decomposition))
            .where(Goal.id == str(goal_uuid))
        )
        return result.scalar_one_or_none()

    async def list_goals(
        self,
        status: Optional[GoalStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Goal]:
        """
        List goals with optional filtering.

        Args:
            status: Filter by status
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of goals
        """
        query = select(Goal).options(selectinload(Goal.decomposition))

        if status:
            query = query.where(Goal.status == status)

        query = query.order_by(Goal.created_at.desc()).limit(limit).offset(offset)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_goals(self, status: Optional[GoalStatus] = None) -> int:
        """Count goals with optional status filter."""
        query = select(func.count(Goal.id))
        if status:
            query = query.where(Goal.status == status)
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def pause_goal(self, goal_id: str) -> bool:
        """
        Pause an active goal.

        Args:
            goal_id: The goal's UUID

        Returns:
            True if paused, False if not found or invalid state
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        if not goal.can_transition_to(GoalStatus.PAUSED):
            logger.warning(f"Cannot pause goal {goal_id} in state {goal.status}")
            return False

        goal.status = GoalStatus.PAUSED
        logger.info(f"Paused goal {goal_id}")

        await self._run_hooks("on_pause", goal)
        return True

    async def resume_goal(self, goal_id: str) -> bool:
        """
        Resume a paused goal.

        Args:
            goal_id: The goal's UUID

        Returns:
            True if resumed, False if not found or invalid state
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        if not goal.can_transition_to(GoalStatus.ACTIVE):
            logger.warning(f"Cannot resume goal {goal_id} in state {goal.status}")
            return False

        goal.status = GoalStatus.ACTIVE
        logger.info(f"Resumed goal {goal_id}")

        await self._run_hooks("on_resume", goal)
        return True

    async def complete_goal(
        self,
        goal_id: str,
        passed: bool = True,
        final_score: Optional[float] = None,
    ) -> bool:
        """
        Mark a goal as completed.

        Args:
            goal_id: The goal's UUID
            passed: Whether the evaluation was passed
            final_score: Optional final evaluation score

        Returns:
            True if completed, False if not found or invalid state
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        if not goal.can_transition_to(GoalStatus.COMPLETED):
            logger.warning(f"Cannot complete goal {goal_id} in state {goal.status}")
            return False

        goal.mark_completed()
        goal.evaluation_passed = passed

        if final_score is not None:
            goal.last_evaluation_score = final_score

        logger.info(f"Completed goal {goal_id} (passed={passed})")

        await self._run_hooks("on_complete", goal)
        return True

    async def fail_goal(self, goal_id: str, reason: str = None) -> bool:
        """
        Mark a goal as failed.

        Args:
            goal_id: The goal's UUID
            reason: Optional reason for failure

        Returns:
            True if failed, False if not found or invalid state
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        if not goal.can_transition_to(GoalStatus.FAILED):
            logger.warning(f"Cannot fail goal {goal_id} in state {goal.status}")
            return False

        goal.mark_failed()
        logger.warning(f"Failed goal {goal_id}: {reason or 'No reason provided'}")

        await self._run_hooks("on_fail", goal)
        return True

    async def update_progress(
        self,
        goal_id: str,
        resources_consumed: Optional[int] = None,
        resources_total: Optional[int] = None,
    ) -> bool:
        """
        Update goal progress.

        Args:
            goal_id: The goal's UUID
            resources_consumed: New count of consumed resources
            resources_total: New total resource count

        Returns:
            True if updated, False if not found
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        if resources_consumed is not None:
            goal.resources_consumed = resources_consumed

        if resources_total is not None:
            goal.resources_total = resources_total

        if goal.resources_total > 0:
            goal.progress_percent = (
                goal.resources_consumed / goal.resources_total
            ) * 100
            goal.progress_percent = min(100.0, max(0.0, goal.progress_percent))

        return True

    async def increment_progress(self, goal_id: str) -> bool:
        """
        Increment consumed resources by 1.

        Args:
            goal_id: The goal's UUID

        Returns:
            True if updated, False if not found
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        goal.resources_consumed += 1

        if goal.resources_total > 0:
            goal.progress_percent = (
                goal.resources_consumed / goal.resources_total
            ) * 100
            goal.progress_percent = min(100.0, max(0.0, goal.progress_percent))

        return True

    async def add_insights(
        self,
        goal_id: str,
        key_insights: List[str],
        action_items: List[str],
    ) -> bool:
        """
        Add extracted insights to a goal.

        Args:
            goal_id: The goal's UUID
            key_insights: List of key insights to add
            action_items: List of action items to add

        Returns:
            True if added, False if not found
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return False

        current_insights = set(goal.key_insights or [])
        current_actions = set(goal.action_items or [])

        current_insights.update(key_insights)
        current_actions.update(action_items)

        goal.key_insights = list(current_insights)
        goal.action_items = list(current_actions)

        return True

    async def check_deadlines(self) -> List[Goal]:
        """
        Check for overdue goals and mark them as failed.

        This should be called periodically (e.g., by a scheduler).

        Returns:
            List of goals that were marked as failed
        """
        now = datetime.now(timezone.utc)

        result = await self.session.execute(
            select(Goal).where(
                and_(
                    Goal.status.in_([GoalStatus.ACTIVE, GoalStatus.PAUSED]),
                    Goal.deadline < now,
                )
            )
        )

        overdue_goals = list(result.scalars().all())

        for goal in overdue_goals:
            await self.fail_goal(str(goal.id), "Deadline passed")

        if overdue_goals:
            logger.info(
                f"Marked {len(overdue_goals)} goals as failed (deadline passed)"
            )

        return overdue_goals

    async def get_insights(self, goal_id: str, limit: int = 10) -> Dict[str, Any]:
        """
        Get insights for a goal.

        Args:
            goal_id: The goal's UUID
            limit: Maximum number of insights to return

        Returns:
            Dictionary with insights and progress info
        """
        goal = await self.get_goal(goal_id)

        if not goal:
            return {}

        return {
            "goal_id": goal.id,
            "description": goal.description,
            "key_insights": (goal.key_insights or [])[:limit],
            "action_items": (goal.action_items or [])[:limit],
            "progress_percent": float(goal.progress_percent)
            if goal.progress_percent
            else 0.0,
            "resources_consumed": goal.resources_consumed or 0,
            "resources_total": goal.resources_total or 0,
            "days_remaining": goal.days_remaining(),
            "status": goal.status.value if goal.status else None,
        }

    async def get_statistics(self) -> Dict[str, Any]:
        """
        Get overall goal statistics.

        Returns:
            Dictionary with counts by status
        """
        stats = {}

        for status in GoalStatus:
            count = await self.count_goals(status)
            stats[status.value] = count

        stats["total"] = sum(stats.values())

        return stats

    async def get_active_goals_for_processing(self, limit: int = 10) -> List[Goal]:
        """
        Get active goals that need more resources.

        Args:
            limit: Maximum number of goals to return

        Returns:
            List of goals that are active and under their resource target
        """
        result = await self.session.execute(
            select(Goal)
            .where(
                and_(
                    Goal.status == GoalStatus.ACTIVE,
                    Goal.resources_consumed < Goal.resources_total,
                )
            )
            .order_by(Goal.deadline.asc())
            .limit(limit)
        )

        return list(result.scalars().all())
