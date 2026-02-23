"""
Goal Decomposer - LLM-Based Goal Breakdown

This module decomposes learning goals into:
- Sub-topics: Specific topics to learn
- Search queries: Queries for finding resources
- Priority order: Recommended learning sequence
- Estimated resources: How many resources to consume

The decomposition uses the existing ChatEngine for LLM inference,
ensuring integration with the local LLM setup.

Design Decisions:
- Prompt engineering for structured JSON output
- Fallback parsing for malformed responses
- Domain-aware query generation
- Realistic resource estimation based on deadline

Usage:
    from src.learning.goal_decomposer import GoalDecomposer
    from src.chat_engine import ChatEngine

    decomposer = GoalDecomposer(chat_engine)
    decomposition = await decomposer.decompose(goal)

    print(decomposition.sub_topics)  # ["Topic 1", "Topic 2", ...]
    print(decomposition.search_queries)  # ["query 1", "query 2", ...]
"""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from src.learning.models import Goal, GoalDecomposition

logger = logging.getLogger(__name__)


class DecompositionError(Exception):
    """Raised when goal decomposition fails."""

    pass


class GoalDecomposer:
    """
    Decomposes learning goals using LLM.

    Takes a goal like "Master DeFi yield strategies by March 15"
    and generates a structured learning plan.
    """

    DECOMPOSITION_PROMPT = """You are an expert curriculum designer. Break down the following learning goal into a structured learning plan.

GOAL: {description}
DOMAINS: {domains}
DAYS_AVAILABLE: {days_remaining}

Analyze this goal and create:
1. 5-8 specific sub-topics that should be learned (ordered by complexity)
2. 10-15 search queries for finding resources (mix of technical and practical)
3. Learning priority order - which sub-topics to learn first (as indices, 0-based)
4. Estimated number of resources needed to master this goal

Output ONLY a valid JSON object in this exact format:
{{
    "sub_topics": ["topic1", "topic2", "topic3", ...],
    "search_queries": ["query1", "query2", "query3", ...],
    "priority_order": [0, 2, 1, 3, 4],
    "estimated_resources": 15,
    "reasoning": "Brief explanation of the learning path and why this order makes sense"
}}

Important guidelines:
- Sub-topics should be specific enough to search for (not too broad)
- Search queries should work on arXiv, YouTube, podcasts, and blogs
- Priority order should start with fundamentals before advanced topics
- Be realistic about time constraints ({days_remaining} days available)
- Mix academic and practical resources
- Consider domain context: {domains}

Output the JSON only, no other text."""

    FALLBACK_PROMPT = """You are a curriculum designer. Create a simple learning plan for:

GOAL: {description}

Output JSON with sub_topics (5 topics), search_queries (10 queries), priority_order, and estimated_resources (10)."""

    def __init__(
        self,
        chat_engine: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the goal decomposer.

        Args:
            chat_engine: The ChatEngine instance for LLM inference
            config: Optional configuration
        """
        self.chat_engine = chat_engine
        self.config = config or {}
        self._fallback_enabled = self.config.get("fallback_enabled", True)

    def _calculate_days_remaining(self, goal: Goal) -> int:
        """Calculate days remaining until deadline."""
        if goal.deadline:
            delta = goal.deadline - datetime.now(timezone.utc)
            return max(1, delta.days)
        return 30

    def _build_prompt(self, goal: Goal) -> str:
        """Build the decomposition prompt for a goal."""
        days_remaining = self._calculate_days_remaining(goal)
        domains = ", ".join(goal.domains or ["general"])

        return self.DECOMPOSITION_PROMPT.format(
            description=goal.description,
            domains=domains,
            days_remaining=days_remaining,
        )

    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """
        Parse JSON from LLM response.

        Handles:
        - Clean JSON responses
        - JSON wrapped in markdown code blocks
        - JSON with leading/trailing text
        """
        if not response:
            return None

        response = response.strip()

        # Try direct parse first
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Try to extract from markdown code block
        code_block_pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
        match = re.search(code_block_pattern, response)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find JSON object in response
        json_pattern = r"\{[\s\S]*\}"
        match = re.search(json_pattern, response)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        return None

    def _validate_decomposition(self, data: Dict[str, Any]) -> bool:
        """Validate decomposition data structure."""
        required_fields = ["sub_topics", "search_queries"]

        for field in required_fields:
            if field not in data:
                return False
            if not isinstance(data[field], list):
                return False
            if len(data[field]) == 0:
                return False

        if "sub_topics" in data and len(data["sub_topics"]) < 3:
            return False

        if "search_queries" in data and len(data["search_queries"]) < 5:
            return False

        return True

    def _create_fallback_decomposition(self, goal: Goal) -> GoalDecomposition:
        """Create a basic decomposition when LLM fails."""
        description = goal.description.lower()

        # Generate basic sub-topics based on goal
        sub_topics = [
            f"Fundamentals of {goal.description[:30]}",
            f"Core concepts and terminology",
            f"Practical applications",
            f"Advanced techniques",
            f"Best practices and common patterns",
        ]

        # Generate basic search queries
        search_queries = [
            f"{goal.description[:50]} tutorial",
            f"{goal.description[:50]} guide",
            f"{goal.description[:50]} introduction",
            f"how to {goal.description[:40]}",
            f"{goal.description[:50]} best practices",
            f"{goal.description[:50]} examples",
            f"{goal.description[:50]} for beginners",
            f"learn {goal.description[:40]}",
            f"{goal.description[:50]} course",
            f"{goal.description[:50]} explained",
        ]

        # Simple priority order (learn in order)
        priority_order = list(range(len(sub_topics)))

        return GoalDecomposition(
            goal_id=goal.id,
            sub_topics=sub_topics,
            search_queries=search_queries,
            priority_order=priority_order,
            estimated_resources=10,
            reasoning="Fallback decomposition due to LLM unavailability",
        )

    async def decompose(self, goal: Goal) -> GoalDecomposition:
        """
        Decompose a goal into sub-topics and search queries.

        Args:
            goal: The goal to decompose

        Returns:
            GoalDecomposition with sub-topics, queries, and priority order

        Raises:
            DecompositionError: If decomposition fails and fallback is disabled
        """
        if not self.chat_engine:
            logger.warning("No chat engine available, using fallback decomposition")
            if self._fallback_enabled:
                return self._create_fallback_decomposition(goal)
            raise DecompositionError("No chat engine available and fallback disabled")

        prompt = self._build_prompt(goal)

        try:
            # Call the chat engine
            # Note: ChatEngine interface varies, we try common patterns
            response = await self._call_chat_engine(prompt)

            if not response:
                raise DecompositionError("Empty response from LLM")

            # Parse the response
            data = self._parse_json_response(response)

            if not data or not self._validate_decomposition(data):
                logger.warning(f"Invalid decomposition data: {data}")
                raise DecompositionError(
                    "Failed to parse valid decomposition from LLM response"
                )

            # Ensure priority_order is valid
            num_topics = len(data.get("sub_topics", []))
            priority_order = data.get("priority_order", list(range(num_topics)))

            if not priority_order or len(priority_order) != num_topics:
                priority_order = list(range(num_topics))

            # Ensure estimated_resources is reasonable
            days = self._calculate_days_remaining(goal)
            estimated = data.get("estimated_resources", max(5, min(30, days // 2)))

            decomposition = GoalDecomposition(
                goal_id=goal.id,
                sub_topics=data.get("sub_topics", []),
                search_queries=data.get("search_queries", []),
                priority_order=priority_order,
                estimated_resources=estimated,
                reasoning=data.get("reasoning"),
            )

            logger.info(
                f"Successfully decomposed goal {goal.id} into {num_topics} sub-topics"
            )
            return decomposition

        except Exception as e:
            logger.error(f"Decomposition failed: {e}")

            if self._fallback_enabled:
                logger.info("Using fallback decomposition")
                return self._create_fallback_decomposition(goal)

            raise DecompositionError(f"Decomposition failed: {e}")

    async def _call_chat_engine(self, prompt: str) -> Optional[str]:
        """
        Call the chat engine with a prompt.

        Handles different ChatEngine interfaces.
        """
        try:
            # Try async generate method
            if hasattr(self.chat_engine, "generate_async"):
                return await self.chat_engine.generate_async(prompt)

            # Try generate_answer method
            if hasattr(self.chat_engine, "generate_answer"):
                result = self.chat_engine.generate_answer(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            # Try __call__ method
            if callable(self.chat_engine):
                result = self.chat_engine(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            # Try chat method
            if hasattr(self.chat_engine, "chat"):
                result = self.chat_engine.chat(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            logger.warning("Could not find a callable method on chat engine")
            return None

        except Exception as e:
            logger.error(f"Chat engine call failed: {e}")
            return None

    async def refine_decomposition(
        self,
        decomposition: GoalDecomposition,
        feedback: str,
    ) -> GoalDecomposition:
        """
        Refine an existing decomposition based on feedback.

        Args:
            decomposition: The existing decomposition
            feedback: User feedback on what to improve

        Returns:
            Updated GoalDecomposition
        """
        if not self.chat_engine:
            return decomposition

        refine_prompt = f"""Refine this learning plan based on feedback.

CURRENT SUB-TOPICS: {json.dumps(decomposition.sub_topics)}
CURRENT QUERIES: {json.dumps(decomposition.search_queries)}
FEEDBACK: {feedback}

Output updated JSON with the same structure, incorporating the feedback."""

        try:
            response = await self._call_chat_engine(refine_prompt)
            data = self._parse_json_response(response)

            if data and self._validate_decomposition(data):
                decomposition.sub_topics = data.get(
                    "sub_topics", decomposition.sub_topics
                )
                decomposition.search_queries = data.get(
                    "search_queries", decomposition.search_queries
                )
                decomposition.reasoning = data.get("reasoning", decomposition.reasoning)

        except Exception as e:
            logger.warning(f"Failed to refine decomposition: {e}")

        return decomposition

    def suggest_search_queries(
        self,
        goal: Goal,
        sub_topic: str,
        source_type: str = "all",
    ) -> List[str]:
        """
        Suggest search queries for a specific sub-topic.

        Args:
            goal: The parent goal
            sub_topic: The specific sub-topic to search for
            source_type: Target source type (arxiv, youtube, podcast, all)

        Returns:
            List of suggested queries
        """
        base_queries = []

        # Academic queries
        if source_type in ["all", "arxiv"]:
            base_queries.extend(
                [
                    f"{sub_topic} research paper",
                    f"{sub_topic} survey",
                    f"{sub_topic} arxiv",
                ]
            )

        # Video content
        if source_type in ["all", "youtube"]:
            base_queries.extend(
                [
                    f"{sub_topic} tutorial",
                    f"{sub_topic} explained",
                    f"{sub_topic} course",
                    f"{sub_topic} lecture",
                ]
            )

        # Podcast/audio
        if source_type in ["all", "podcast"]:
            base_queries.extend(
                [
                    f"{sub_topic} podcast",
                    f"{sub_topic} interview",
                    f"{sub_topic} discussion",
                ]
            )

        return base_queries
