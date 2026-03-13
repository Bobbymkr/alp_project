"""
Tests for ALP Learning Module - Evaluator

Tests cover:
- Evaluation session creation
- Question generation
- Answer scoring
- Pass/fail determination
"""

import pytest
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.evaluator import (
    LearningEvaluator,
    EvaluationError,
    EvaluationResult,
)
from src.learning.models import (
    Goal,
    GoalStatus,
    LearnedResource,
    EvaluationSession,
    EvaluationStatus,
    BenchmarkQuestion,
)


class TestEvaluationSessionCreation:
    """Tests for evaluation session creation."""

    @pytest.mark.asyncio
    async def test_create_session_success(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test successful evaluation session creation."""
        evaluator = LearningEvaluator(db_session)

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=5,
        )

        assert session is not None
        assert session.id is not None
        assert session.goal_id == sample_goal.id
        assert session.status == EvaluationStatus.CREATED

    @pytest.mark.asyncio
    async def test_create_session_generates_questions(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test that session creation generates questions."""
        evaluator = LearningEvaluator(db_session)

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=5,
        )

        # Questions should be created
        from sqlalchemy import select

        result = await db_session.execute(
            select(BenchmarkQuestion).where(BenchmarkQuestion.session_id == session.id)
        )
        questions = list(result.scalars().all())

        assert len(questions) == 5

    @pytest.mark.asyncio
    async def test_create_session_no_learned_resources(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
    ):
        """Test that session creation fails without learned resources."""
        evaluator = LearningEvaluator(db_session)

        with pytest.raises(EvaluationError, match="No learned resources"):
            await evaluator.create_evaluation_session(goal_id=sample_goal.id)

    @pytest.mark.asyncio
    async def test_create_session_invalid_goal(self, db_session: AsyncSession):
        """Test that session creation fails with invalid goal."""
        evaluator = LearningEvaluator(db_session)

        with pytest.raises(EvaluationError, match="Goal not found"):
            await evaluator.create_evaluation_session(goal_id="invalid-id")


class TestEvaluationExecution:
    """Tests for running evaluations."""

    @pytest.mark.asyncio
    async def test_run_evaluation(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test running a complete evaluation."""
        evaluator = LearningEvaluator(db_session)

        # Create session
        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )

        # Run evaluation
        result = await evaluator.run_evaluation(session)

        assert result is not None
        assert result.session is not None
        assert 0 <= result.overall_score <= 1
        assert 0 <= result.recall_score <= 1
        assert 0 <= result.comprehension_score <= 1
        assert 0 <= result.application_score <= 1

    @pytest.mark.asyncio
    async def test_evaluation_updates_session_status(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test that evaluation updates session status."""
        evaluator = LearningEvaluator(db_session)

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )

        await evaluator.run_evaluation(session)

        assert session.status == EvaluationStatus.COMPLETED
        assert session.completed_at is not None

    @pytest.mark.asyncio
    async def test_evaluation_pass_threshold(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test that pass threshold is respected."""
        evaluator = LearningEvaluator(db_session, config={"pass_threshold": 0.7})

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )

        result = await evaluator.run_evaluation(session)

        # Check that passed matches threshold
        if result.overall_score >= 0.7:
            assert result.passed is True
        else:
            assert result.passed is False


class TestQuestionScoring:
    """Tests for answer scoring."""

    @pytest.mark.asyncio
    async def test_score_simple_answer(self, db_session: AsyncSession):
        """Test simple keyword-based scoring."""
        evaluator = LearningEvaluator(db_session)

        question = BenchmarkQuestion(
            question="What is liquidity?",
            expected_topics=["liquidity", "pool", "trading"],
            expected_actionables=[],
            difficulty="recall",
            order_index=0,
        )

        result = evaluator._simple_score(
            question,
            "Liquidity refers to how easily assets can be traded in a pool.",
        )

        assert "liquidity" in " ".join(result["topics_covered"]).lower()
        assert result["correctness"] > 0

    @pytest.mark.asyncio
    async def test_score_empty_answer(self, db_session: AsyncSession):
        """Test scoring an empty answer."""
        evaluator = LearningEvaluator(db_session)

        question = BenchmarkQuestion(
            question="What is liquidity?",
            expected_topics=["liquidity"],
            expected_actionables=[],
            difficulty="recall",
            order_index=0,
        )

        result = evaluator._simple_score(question, "")

        assert result["correctness"] == 0


class TestEvaluationHistory:
    """Tests for evaluation history."""

    @pytest.mark.asyncio
    async def test_get_evaluation_history(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test retrieving evaluation history."""
        evaluator = LearningEvaluator(db_session)

        # Create and run an evaluation
        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )
        await evaluator.run_evaluation(session)

        # Get history
        history = await evaluator.get_evaluation_history(sample_goal.id)

        assert len(history) >= 1
        assert history[0].id == session.id

    @pytest.mark.asyncio
    async def test_get_latest_evaluation(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test retrieving the latest evaluation."""
        evaluator = LearningEvaluator(db_session)

        # Create and run an evaluation
        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )
        await evaluator.run_evaluation(session)

        latest = await evaluator.get_latest_evaluation(sample_goal.id)

        assert latest is not None
        assert latest.id == session.id


class TestEvaluationAbandon:
    """Tests for abandoning evaluations."""

    @pytest.mark.asyncio
    async def test_abandon_in_progress_evaluation(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test abandoning an in-progress evaluation."""
        evaluator = LearningEvaluator(db_session)

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )

        # Manually set to in_progress
        session.status = EvaluationStatus.IN_PROGRESS
        await db_session.flush()

        result = await evaluator.abandon_evaluation(session.id)

        assert result is True
        assert session.status == EvaluationStatus.ABANDONED

    @pytest.mark.asyncio
    async def test_abandon_completed_evaluation_fails(
        self,
        db_session: AsyncSession,
        sample_goal: Goal,
        sample_learned_resource: LearnedResource,
    ):
        """Test that completed evaluations cannot be abandoned."""
        evaluator = LearningEvaluator(db_session)

        session = await evaluator.create_evaluation_session(
            goal_id=sample_goal.id,
            num_questions=3,
        )
        await evaluator.run_evaluation(session)

        result = await evaluator.abandon_evaluation(session.id)

        assert result is False
        assert session.status == EvaluationStatus.COMPLETED


class TestContentSummary:
    """Tests for content summary building."""

    @pytest.mark.asyncio
    async def test_build_content_summary(
        self,
        db_session: AsyncSession,
        sample_learned_resource: LearnedResource,
    ):
        """Test building content summary from learned resources."""
        evaluator = LearningEvaluator(db_session)

        summary = evaluator._build_content_summary([sample_learned_resource])

        assert sample_learned_resource.title in summary
        assert len(summary) > 0


class TestFallbackQuestions:
    """Tests for fallback question generation."""

    @pytest.mark.asyncio
    async def test_create_fallback_questions(
        self,
        db_session: AsyncSession,
        sample_learned_resource: LearnedResource,
    ):
        """Test creating fallback questions when LLM is unavailable."""
        evaluator = LearningEvaluator(db_session)

        questions = evaluator._create_fallback_questions(
            [sample_learned_resource],
            num_questions=5,
        )

        assert len(questions) == 5
        assert all("question" in q for q in questions)
        assert all("expected_topics" in q for q in questions)
        assert all("difficulty" in q for q in questions)
