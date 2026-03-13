"""
Evaluator - Benchmark-Based Knowledge Assessment

This module evaluates learning through benchmark testing:
- Generate benchmark questions from learned content
- Test recall, comprehension, and application
- Calculate scores and determine pass/fail
- Update goal status based on evaluation

Evaluation Types:
- Recall: Can you remember the facts?
- Comprehension: Can you explain the concepts?
- Application: Can you apply the knowledge?

Design:
- Questions generated from learned content using LLM
- ALP answers questions using RAG on learned content
- Scores calculated by comparing to expected topics
- Pass threshold configurable (default 70%)

Usage:
    from src.learning.evaluator import LearningEvaluator

    evaluator = LearningEvaluator(
        session=db_session,
        chat_engine=chat_engine,
        config={"pass_threshold": 0.7},
    )

    session = await evaluator.create_evaluation_session(goal_id)
    result = await evaluator.run_evaluation(session)

    if result.passed:
        await goal_engine.complete_goal(goal_id, passed=True)
"""

import logging
import json
import re
import random
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Set
from uuid import UUID, uuid4

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.learning.models import (
    Goal,
    GoalStatus,
    LearnedResource,
    EvaluationSession,
    EvaluationStatus,
    BenchmarkQuestion,
)

logger = logging.getLogger(__name__)


class EvaluationError(Exception):
    """Raised when evaluation fails."""

    pass


class EvaluationResult:
    """Result of an evaluation session."""

    def __init__(
        self,
        session: EvaluationSession,
        passed: bool,
        overall_score: float,
        recall_score: float,
        comprehension_score: float,
        application_score: float,
    ):
        self.session = session
        self.passed = passed
        self.overall_score = overall_score
        self.recall_score = recall_score
        self.comprehension_score = comprehension_score
        self.application_score = application_score

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session.id if self.session else None,
            "passed": self.passed,
            "overall_score": self.overall_score,
            "recall_score": self.recall_score,
            "comprehension_score": self.comprehension_score,
            "application_score": self.application_score,
        }


class LearningEvaluator:
    """
    Evaluates learning through benchmark testing.

    Responsibilities:
    - Create evaluation sessions
    - Generate benchmark questions
    - Administer tests via LLM
    - Score answers
    - Track evaluation history
    """

    QUESTION_GENERATION_PROMPT = """Generate {num_questions} benchmark questions to test understanding of the following learned content.

CONTENT SUMMARY:
{content_summary}

LEARNING GOAL: {goal_description}

Generate questions at three difficulty levels:
- Recall (basic facts): {recall_count} questions
- Comprehension (explanations): {comprehension_count} questions
- Application (scenarios): {application_count} questions

For each question, provide:
1. The question text
2. Expected topics that should be covered in the answer
3. Expected actionable items that should be mentioned (if applicable)
4. The difficulty level

Output as JSON:
{{
    "questions": [
        {{
            "question": "What is X?",
            "expected_topics": ["topic1", "topic2"],
            "expected_actionables": ["action1"],
            "difficulty": "recall"
        }},
        ...
    ]
}}

Output the JSON only, no other text."""

    SCORING_PROMPT = """Evaluate the following answer to a question.

QUESTION: {question}

ANSWER: {answer}

EXPECTED TOPICS: {expected_topics}
EXPECTED ACTIONABLES: {expected_actionables}

Score the answer on:
1. Topics covered (which expected topics were mentioned?)
2. Topics missing (which expected topics were missing?)
3. Actionables found (which actionables were mentioned?)
4. Overall correctness (0-1)

Output as JSON:
{{
    "topics_covered": ["topic1", ...],
    "topics_missing": ["topic2", ...],
    "actionables_found": ["action1", ...],
    "correctness": 0.8,
    "reasoning": "Brief explanation"
}}

Output the JSON only, no other text."""

    def __init__(
        self,
        session: AsyncSession,
        chat_engine: Optional[Any] = None,
        learning_processor: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the evaluator.

        Args:
            session: Database session
            chat_engine: For question generation and answering
            learning_processor: For searching learned content
            config: Optional configuration
        """
        self.session = session
        self.chat_engine = chat_engine
        self.learning_processor = learning_processor
        self.config = config or {}

        self.pass_threshold = self.config.get("pass_threshold", 0.7)
        self.questions_per_session = self.config.get("questions_per_session", 10)
        self.recall_weight = self.config.get("recall_weight", 0.3)
        self.comprehension_weight = self.config.get("comprehension_weight", 0.4)
        self.application_weight = self.config.get("application_weight", 0.3)

    async def create_evaluation_session(
        self,
        goal_id: str,
        num_questions: Optional[int] = None,
    ) -> EvaluationSession:
        """
        Create a new evaluation session for a goal.

        Args:
            goal_id: The goal to evaluate
            num_questions: Number of questions (default from config)

        Returns:
            EvaluationSession with generated questions
        """
        num_questions = num_questions or self.questions_per_session

        # Get the goal
        goal = await self._get_goal(goal_id)
        if not goal:
            raise EvaluationError(f"Goal not found: {goal_id}")

        # Get learned resources for this goal
        learned_resources = await self._get_learned_resources(goal_id)

        if not learned_resources:
            raise EvaluationError(f"No learned resources found for goal: {goal_id}")

        # Create session
        eval_session = EvaluationSession(
            goal_id=goal_id,
            benchmark_id=str(uuid4()),
            status=EvaluationStatus.CREATED,
        )

        self.session.add(eval_session)
        await self.session.flush()

        # Generate questions
        questions = await self._generate_questions(
            goal=goal,
            learned_resources=learned_resources,
            num_questions=num_questions,
        )

        # Store questions
        for i, q in enumerate(questions):
            question = BenchmarkQuestion(
                session_id=eval_session.id,
                question=q["question"],
                expected_topics=q["expected_topics"],
                expected_actionables=q.get("expected_actionables", []),
                difficulty=q.get("difficulty", "comprehension"),
                order_index=i,
            )
            self.session.add(question)

        await self.session.flush()

        logger.info(
            f"Created evaluation session {eval_session.id} with {len(questions)} questions"
        )
        return eval_session

    async def run_evaluation(
        self,
        eval_session: EvaluationSession,
    ) -> EvaluationResult:
        """
        Run an evaluation session.

        This will:
        1. Iterate through questions
        2. Use ALP to answer each question (RAG on learned content)
        3. Score each answer
        4. Calculate overall scores

        Args:
            eval_session: The evaluation session to run

        Returns:
            EvaluationResult with scores
        """
        # Load questions
        result = await self.session.execute(
            select(BenchmarkQuestion)
            .where(BenchmarkQuestion.session_id == eval_session.id)
            .order_by(BenchmarkQuestion.order_index)
        )
        questions = list(result.scalars().all())

        if not questions:
            raise EvaluationError("No questions found in evaluation session")

        # Update status
        eval_session.status = EvaluationStatus.IN_PROGRESS  # type: ignore
        await self.session.flush()

        # Get goal for context
        goal = await self._get_goal(str(eval_session.goal_id))

        # Answer each question
        recall_scores = []
        comprehension_scores = []
        application_scores = []

        for question in questions:
            try:
                # Generate answer using learned content
                answer = await self._answer_question(question, goal)

                # Score the answer
                score_result = await self._score_answer(question, answer)

                # Update question with results
                question.alp_answer = answer  # type: ignore
                question.topics_covered = score_result.get("topics_covered", [])  # type: ignore
                question.topics_missing = score_result.get("topics_missing", [])  # type: ignore
                question.actionables_found = score_result.get("actionables_found", [])  # type: ignore
                question.confidence_score = score_result.get("correctness", 0.5)  # type: ignore
                question.answered_correctly = score_result.get("correctness", 0) >= 0.7  # type: ignore
                question.answered_at = datetime.now(timezone.utc)  # type: ignore

                # Track scores by difficulty
                correctness = score_result.get("correctness", 0)
                if question.difficulty == "recall":
                    recall_scores.append(correctness)
                elif question.difficulty == "comprehension":
                    comprehension_scores.append(correctness)
                else:
                    application_scores.append(correctness)

            except Exception as e:
                logger.error(f"Failed to evaluate question {question.id}: {e}")
                question.alp_answer = f"Error: {str(e)}"  # type: ignore
                question.answered_correctly = False  # type: ignore

        await self.session.flush()

        # Calculate scores
        recall_score = sum(recall_scores) / len(recall_scores) if recall_scores else 0
        comprehension_score = (
            sum(comprehension_scores) / len(comprehension_scores)
            if comprehension_scores
            else 0
        )
        application_score = (
            sum(application_scores) / len(application_scores)
            if application_scores
            else 0
        )

        # Weighted overall score
        overall_score = (
            recall_score * self.recall_weight
            + comprehension_score * self.comprehension_weight
            + application_score * self.application_weight
        )

        # Determine pass/fail
        passed = overall_score >= self.pass_threshold

        # Update session
        eval_session.recall_score = recall_score  # type: ignore
        eval_session.comprehension_score = comprehension_score  # type: ignore
        eval_session.application_score = application_score  # type: ignore
        eval_session.overall_score = overall_score  # type: ignore
        eval_session.passed = passed  # type: ignore
        eval_session.status = EvaluationStatus.COMPLETED  # type: ignore
        eval_session.completed_at = datetime.now(timezone.utc)  # type: ignore

        await self.session.flush()

        logger.info(
            f"Evaluation completed: {overall_score:.2%} ({'PASS' if passed else 'FAIL'})"
        )

        return EvaluationResult(
            session=eval_session,
            passed=passed,
            overall_score=overall_score,
            recall_score=recall_score,
            comprehension_score=comprehension_score,
            application_score=application_score,
        )

    async def _get_goal(self, goal_id: str) -> Optional[Goal]:
        """Get a goal by ID."""
        try:
            goal_uuid = UUID(goal_id)
        except ValueError:
            return None

        result = await self.session.execute(
            select(Goal).where(Goal.id == str(goal_uuid))
        )
        return result.scalar_one_or_none()

    async def _get_learned_resources(self, goal_id: str) -> List[LearnedResource]:
        """Get learned resources for a goal."""
        result = await self.session.execute(
            select(LearnedResource).where(LearnedResource.goal_id == goal_id)
        )
        return list(result.scalars().all())

    async def _generate_questions(
        self,
        goal: Goal,
        learned_resources: List[LearnedResource],
        num_questions: int,
    ) -> List[Dict[str, Any]]:
        """
        Generate benchmark questions from learned content.

        Args:
            goal: The learning goal
            learned_resources: Learned resources to test
            num_questions: Number of questions to generate

        Returns:
            List of question dictionaries
        """
        if not self.chat_engine:
            logger.warning("No chat engine, using fallback questions")
            return self._create_fallback_questions(learned_resources, num_questions)

        # Build content summary from learned resources
        content_summary = self._build_content_summary(learned_resources)

        # Calculate question distribution
        recall_count = max(1, int(num_questions * 0.3))
        comprehension_count = max(1, int(num_questions * 0.4))
        application_count = max(1, num_questions - recall_count - comprehension_count)

        prompt = self.QUESTION_GENERATION_PROMPT.format(
            num_questions=num_questions,
            content_summary=content_summary[:4000],
            goal_description=goal.description,
            recall_count=recall_count,
            comprehension_count=comprehension_count,
            application_count=application_count,
        )

        try:
            response = await self._call_chat_engine(prompt)

            if response:
                data = self._parse_json_response(response)
                if data and "questions" in data:
                    return data["questions"][:num_questions]  # type: ignore
        except Exception as e:
            logger.error(f"Question generation failed: {e}")

        return self._create_fallback_questions(learned_resources, num_questions)

    def _build_content_summary(
        self,
        learned_resources: List[LearnedResource],
    ) -> str:
        """Build a summary of learned content for question generation."""
        summaries = []

        for resource in learned_resources:
            summary_parts = [f"Resource: {resource.title}"]

            if resource.key_insights:
                summary_parts.append(
                    f"Key Insights: {', '.join(resource.key_insights[:3])}"
                )

            if resource.action_items:
                summary_parts.append(f"Actions: {', '.join(resource.action_items[:3])}")

            if resource.decision_frameworks:
                summary_parts.append(
                    f"Frameworks: {', '.join(resource.decision_frameworks[:2])}"
                )

            summaries.append("\n".join(summary_parts))

        return "\n\n".join(summaries)

    def _create_fallback_questions(
        self,
        learned_resources: List[LearnedResource],
        num_questions: int,
    ) -> List[Dict[str, Any]]:
        """Create basic questions from learned content when LLM unavailable."""
        questions = []

        # Collect all insights and actions
        all_insights: List[str] = []
        all_actions: List[str] = []

        for resource in learned_resources:
            all_insights.extend(resource.key_insights or [])
            all_actions.extend(resource.action_items or [])

        # Create recall questions from insights
        for i, insight in enumerate(all_insights[: num_questions // 2]):
            questions.append(
                {
                    "question": f"What did you learn about: {insight[:50]}...?",
                    "expected_topics": [insight[:100]],
                    "expected_actionables": [],
                    "difficulty": "recall",
                }
            )

        # Create comprehension questions
        for i, action in enumerate(all_actions[: num_questions // 3]):
            questions.append(
                {
                    "question": f"Explain how to: {action[:50]}...",
                    "expected_topics": [],
                    "expected_actionables": [action[:100]],
                    "difficulty": "comprehension",
                }
            )

        # Fill remaining with application questions
        while len(questions) < num_questions:
            questions.append(
                {
                    "question": f"How would you apply what you learned about this topic?",
                    "expected_topics": [],
                    "expected_actionables": [],
                    "difficulty": "application",
                }
            )

        return questions[:num_questions]

    async def _answer_question(
        self,
        question: BenchmarkQuestion,
        goal: Optional[Goal],
    ) -> str:
        """
        Answer a question using learned content.

        Uses RAG on the learned_content collection.
        """
        if self.learning_processor:
            # Search learned content
            results = await self.learning_processor.search_learned_content(
                query=str(question.question),
                goal_id=goal.id if goal else None,
                n_results=3,
            )

            if results:
                context = "\n\n".join(
                    r.get("document", "")[:500] for r in results if r.get("document")
                )

                if context and self.chat_engine:
                    answer_prompt = f"""Answer the following question based on the learned content.

QUESTION: {question.question}

LEARNED CONTENT:
{context}

Provide a clear, comprehensive answer."""

                    return (
                        await self._call_chat_engine(answer_prompt)
                        or "Unable to generate answer."
                    )

        # Fallback: use chat engine directly
        if self.chat_engine:
            return (
                await self._call_chat_engine(question.question)
                or "Unable to generate answer."
            )

        return "No answer available."

    async def _score_answer(
        self,
        question: BenchmarkQuestion,
        answer: str,
    ) -> Dict[str, Any]:
        """
        Score an answer against expected topics.

        Uses LLM to evaluate answer quality.
        """
        if not self.chat_engine:
            # Simple keyword matching fallback
            return self._simple_score(question, answer)

        prompt = self.SCORING_PROMPT.format(
            question=question.question,
            answer=answer[:1000],
            expected_topics=question.expected_topics or [],
            expected_actionables=question.expected_actionables or [],
        )

        try:
            response = await self._call_chat_engine(prompt)

            if response:
                data = self._parse_json_response(response)
                if data:
                    return data
        except Exception as e:
            logger.error(f"Scoring failed: {e}")

        return self._simple_score(question, answer)

    def _simple_score(
        self,
        question: BenchmarkQuestion,
        answer: str,
    ) -> Dict[str, Any]:
        """Simple keyword-based scoring."""
        answer_lower = answer.lower()

        topics_covered = []
        topics_missing = []
        actionables_found = []

        # Check topics
        for topic in question.expected_topics or []:  # type: ignore
            topic_words = topic.lower().split()
            if any(word in answer_lower for word in topic_words if len(word) > 3):
                topics_covered.append(topic)
            else:
                topics_missing.append(topic)

        # Check actionables
        for action in question.expected_actionables or []:  # type: ignore
            action_words = action.lower().split()
            if any(word in answer_lower for word in action_words if len(word) > 3):
                actionables_found.append(action)

        # Calculate correctness
        total_expected = len(question.expected_topics or []) + len(
            question.expected_actionables or []
        )
        total_found = len(topics_covered) + len(actionables_found)

        correctness = total_found / total_expected if total_expected > 0 else 0.5

        return {
            "topics_covered": topics_covered,
            "topics_missing": topics_missing,
            "actionables_found": actionables_found,
            "correctness": correctness,
        }

    async def _call_chat_engine(self, prompt: str) -> Optional[str]:
        """Call the chat engine with a prompt."""
        try:
            if self.chat_engine and hasattr(self.chat_engine, "generate_async"):
                return await self.chat_engine.generate_async(prompt)  # type: ignore

            if self.chat_engine and hasattr(self.chat_engine, "generate_answer"):
                result = self.chat_engine.generate_answer(prompt)  # type: ignore
                if hasattr(result, "__await__"):
                    return await result # type: ignore
                return str(result)

            if callable(self.chat_engine):
                result = self.chat_engine(prompt)
                if hasattr(result, "__await__"):
                    return await result # type: ignore
                return str(result)

            return None

        except Exception as e:
            logger.error(f"Chat engine call failed: {e}")
            return None

    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse JSON from LLM response."""
        if not response:
            return None

        response = response.strip()

        try:
            return dict(json.loads(response))
        except json.JSONDecodeError:
            pass

        code_block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
        if code_block:
            try:
                return dict(json.loads(code_block.group(1)))
            except json.JSONDecodeError:
                pass

        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                return dict(json.loads(json_match.group()))
            except json.JSONDecodeError:
                pass

        return None

    async def get_evaluation_history(
        self,
        goal_id: str,
        limit: int = 10,
    ) -> List[EvaluationSession]:
        """
        Get evaluation history for a goal.

        Args:
            goal_id: The goal's UUID
            limit: Maximum results

        Returns:
            List of evaluation sessions
        """
        result = await self.session.execute(
            select(EvaluationSession)
            .where(EvaluationSession.goal_id == goal_id)
            .options(selectinload(EvaluationSession.questions))
            .order_by(EvaluationSession.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_latest_evaluation(
        self,
        goal_id: str,
    ) -> Optional[EvaluationSession]:
        """Get the most recent evaluation for a goal."""
        sessions = await self.get_evaluation_history(goal_id, limit=1)
        return sessions[0] if sessions else None

    async def get_evaluation_statistics(self) -> Dict[str, Any]:
        """Get overall evaluation statistics."""
        result = await self.session.execute(
            select(EvaluationSession.status, func.count(EvaluationSession.id)).group_by(
                EvaluationSession.status
            )
        )

        stats: Dict[str, Any] = {"by_status": {}, "total": 0, "passed": 0, "failed": 0}

        for row in result:
            status = row[0].value if row[0] else "unknown"
            count = row[1]
            stats["by_status"][status] = count
            stats["total"] += count

        # Get pass/fail counts
        result = await self.session.execute(
            select(EvaluationSession.passed, func.count(EvaluationSession.id))
            .where(EvaluationSession.status == EvaluationStatus.COMPLETED)
            .group_by(EvaluationSession.passed)
        )

        for row in result:
            if row[0] is True:
                stats["passed"] = row[1]
            elif row[0] is False:
                stats["failed"] = row[1]

        return stats

    async def abandon_evaluation(
        self,
        session_id: str,
    ) -> bool:
        """Abandon an in-progress evaluation."""
        try:
            eval_uuid = UUID(session_id)
        except ValueError:
            return False

        result = await self.session.execute(
            select(EvaluationSession).where(EvaluationSession.id == str(eval_uuid))
        )
        eval_session = result.scalar_one_or_none()

        if not eval_session:
            return False

        if eval_session.status != EvaluationStatus.IN_PROGRESS:
            return False

        eval_session.status = EvaluationStatus.ABANDONED  # type: ignore
        await self.session.flush()

        logger.info(f"Abandoned evaluation {session_id}")
        return True
