"""
Tests for ALP Learning Module - Goal Engine

Tests cover:
- Goal creation and validation
- State transitions
- Progress tracking
- Deadline management
"""

import pytest
from datetime import datetime, timezone, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.goal_engine import (
    GoalEngine,
    GoalValidationError,
    GoalStateError,
)
from src.learning.models import Goal, GoalStatus, GoalDecomposition


class TestGoalCreation:
    """Tests for goal creation."""

    @pytest.mark.asyncio
    async def test_create_goal_success(
        self, db_session: AsyncSession, sample_goal_data
    ):
        """Test successful goal creation."""
        engine = GoalEngine(db_session)

        goal = await engine.create_goal(
            description=sample_goal_data["description"],
            deadline=sample_goal_data["deadline"],
            domains=sample_goal_data["domains"],
            auto_decompose=False,
        )

        assert goal is not None
        assert goal.id is not None
        assert goal.description == sample_goal_data["description"]
        assert goal.status == GoalStatus.ACTIVE
        assert goal.domains == sample_goal_data["domains"]
        assert goal.progress_percent == 0.0

    @pytest.mark.asyncio
    async def test_create_goal_short_description(self, db_session: AsyncSession):
        """Test that short descriptions are rejected."""
        engine = GoalEngine(db_session)

        with pytest.raises(GoalValidationError, match="at least 10 characters"):
            await engine.create_goal(
                description="too short",
                deadline=datetime.now(timezone.utc) + timedelta(days=30),
                domains=["technology"],
            )

    @pytest.mark.asyncio
    async def test_create_goal_past_deadline(self, db_session: AsyncSession):
        """Test that past deadlines are rejected."""
        engine = GoalEngine(db_session)

        with pytest.raises(GoalValidationError, match="must be in the future"):
            await engine.create_goal(
                description="A valid goal description",
                deadline=datetime.now(timezone.utc) - timedelta(days=1),
                domains=["technology"],
            )

    @pytest.mark.asyncio
    async def test_create_goal_invalid_domain(self, db_session: AsyncSession):
        """Test that invalid domains are rejected."""
        engine = GoalEngine(db_session)

        with pytest.raises(GoalValidationError, match="Invalid domains"):
            await engine.create_goal(
                description="A valid goal description",
                deadline=datetime.now(timezone.utc) + timedelta(days=30),
                domains=["invalid_domain"],
            )

    @pytest.mark.asyncio
    async def test_create_goal_no_domains(self, db_session: AsyncSession):
        """Test that missing domains are rejected."""
        engine = GoalEngine(db_session)

        with pytest.raises(GoalValidationError, match="At least one domain"):
            await engine.create_goal(
                description="A valid goal description",
                deadline=datetime.now(timezone.utc) + timedelta(days=30),
                domains=[],
            )


class TestGoalRetrieval:
    """Tests for goal retrieval."""

    @pytest.mark.asyncio
    async def test_get_goal_by_id(self, db_session: AsyncSession, sample_goal: Goal):
        """Test retrieving a goal by ID."""
        engine = GoalEngine(db_session)

        retrieved = await engine.get_goal(sample_goal.id)

        assert retrieved is not None
        assert retrieved.id == sample_goal.id
        assert retrieved.description == sample_goal.description

    @pytest.mark.asyncio
    async def test_get_goal_invalid_id(self, db_session: AsyncSession):
        """Test retrieving with invalid ID."""
        engine = GoalEngine(db_session)

        retrieved = await engine.get_goal("invalid-uuid")

        assert retrieved is None

    @pytest.mark.asyncio
    async def test_list_goals(self, db_session: AsyncSession, sample_goal: Goal):
        """Test listing goals."""
        engine = GoalEngine(db_session)

        goals = await engine.list_goals()

        assert len(goals) >= 1
        assert any(g.id == sample_goal.id for g in goals)

    @pytest.mark.asyncio
    async def test_list_goals_by_status(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test filtering goals by status."""
        engine = GoalEngine(db_session)

        active_goals = await engine.list_goals(status=GoalStatus.ACTIVE)
        paused_goals = await engine.list_goals(status=GoalStatus.PAUSED)

        assert any(g.id == sample_goal.id for g in active_goals)
        assert not any(g.id == sample_goal.id for g in paused_goals)


class TestGoalStateTransitions:
    """Tests for goal state machine."""

    @pytest.mark.asyncio
    async def test_pause_active_goal(self, db_session: AsyncSession, sample_goal: Goal):
        """Test pausing an active goal."""
        engine = GoalEngine(db_session)

        result = await engine.pause_goal(sample_goal.id)

        assert result is True
        assert sample_goal.status == GoalStatus.PAUSED

    @pytest.mark.asyncio
    async def test_resume_paused_goal(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test resuming a paused goal."""
        engine = GoalEngine(db_session)

        # First pause
        await engine.pause_goal(sample_goal.id)

        # Then resume
        result = await engine.resume_goal(sample_goal.id)

        assert result is True
        assert sample_goal.status == GoalStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_pause_completed_goal_fails(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test that pausing a completed goal fails."""
        engine = GoalEngine(db_session)

        # Complete the goal
        await engine.complete_goal(sample_goal.id)

        # Try to pause
        result = await engine.pause_goal(sample_goal.id)

        assert result is False
        assert sample_goal.status == GoalStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_complete_goal(self, db_session: AsyncSession, sample_goal: Goal):
        """Test completing a goal."""
        engine = GoalEngine(db_session)

        result = await engine.complete_goal(
            sample_goal.id, passed=True, final_score=0.85
        )

        assert result is True
        assert sample_goal.status == GoalStatus.COMPLETED
        assert sample_goal.evaluation_passed is True
        assert float(sample_goal.last_evaluation_score) == 0.85
        assert sample_goal.progress_percent == 100.0

    @pytest.mark.asyncio
    async def test_fail_goal(self, db_session: AsyncSession, sample_goal: Goal):
        """Test failing a goal."""
        engine = GoalEngine(db_session)

        result = await engine.fail_goal(sample_goal.id, reason="Test failure")

        assert result is True
        assert sample_goal.status == GoalStatus.FAILED


class TestGoalProgress:
    """Tests for progress tracking."""

    @pytest.mark.asyncio
    async def test_update_progress(self, db_session: AsyncSession, sample_goal: Goal):
        """Test updating goal progress."""
        engine = GoalEngine(db_session)

        result = await engine.update_progress(
            sample_goal.id,
            resources_consumed=5,
            resources_total=10,
        )

        assert result is True
        assert sample_goal.resources_consumed == 5
        assert sample_goal.resources_total == 10
        assert float(sample_goal.progress_percent) == 50.0

    @pytest.mark.asyncio
    async def test_increment_progress(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test incrementing progress."""
        engine = GoalEngine(db_session)

        sample_goal.resources_total = 10
        await db_session.flush()

        await engine.increment_progress(sample_goal.id)
        await engine.increment_progress(sample_goal.id)

        assert sample_goal.resources_consumed == 2
        assert float(sample_goal.progress_percent) == 20.0

    @pytest.mark.asyncio
    async def test_progress_capped_at_100(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test that progress is capped at 100%."""
        engine = GoalEngine(db_session)

        result = await engine.update_progress(
            sample_goal.id,
            resources_consumed=15,
            resources_total=10,
        )

        assert float(sample_goal.progress_percent) == 100.0


class TestGoalInsights:
    """Tests for insight management."""

    @pytest.mark.asyncio
    async def test_add_insights(self, db_session: AsyncSession, sample_goal: Goal):
        """Test adding insights to a goal."""
        engine = GoalEngine(db_session)

        result = await engine.add_insights(
            sample_goal.id,
            key_insights=["Insight 1", "Insight 2"],
            action_items=["Action 1"],
        )

        assert result is True
        assert "Insight 1" in sample_goal.key_insights
        assert "Insight 2" in sample_goal.key_insights
        assert "Action 1" in sample_goal.action_items

    @pytest.mark.asyncio
    async def test_add_insights_deduplicates(
        self, db_session: AsyncSession, sample_goal: Goal
    ):
        """Test that insights are deduplicated."""
        engine = GoalEngine(db_session)

        await engine.add_insights(
            sample_goal.id,
            key_insights=["Same insight"],
            action_items=[],
        )
        await engine.add_insights(
            sample_goal.id,
            key_insights=["Same insight", "New insight"],
            action_items=[],
        )

        assert sample_goal.key_insights.count("Same insight") == 1
        assert "New insight" in sample_goal.key_insights


class TestDeadlineCheck:
    """Tests for deadline checking."""

    @pytest.mark.asyncio
    async def test_check_deadlines_marks_overdue(self, db_session: AsyncSession):
        """Test that overdue goals are marked as failed."""
        from datetime import datetime, timezone, timedelta
        from uuid import uuid4
        import asyncio

        now = datetime.now(timezone.utc)
        past_deadline = now - timedelta(days=1)
        goal_id = str(uuid4())

        goal = Goal(
            id=goal_id,
            description="Overdue goal for testing",
            deadline=past_deadline,
            status=GoalStatus.ACTIVE,
            domains=["technology"],
        )
        goal.created_at = now - timedelta(days=2)

        db_session.add(goal)
        await db_session.commit()

        engine = GoalEngine(db_session)
        failed_goals = await engine.check_deadlines()

        assert len(failed_goals) >= 1, (
            f"Expected at least 1 failed goal, got {len(failed_goals)}"
        )
        assert any(str(g.id) == goal_id for g in failed_goals)

    @pytest.mark.asyncio
    async def test_days_remaining(self, db_session: AsyncSession, sample_goal: Goal):
        """Test days remaining calculation."""
        assert sample_goal.days_remaining() > 0
        assert sample_goal.days_remaining() <= 30
