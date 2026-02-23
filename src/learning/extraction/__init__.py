"""
Actionable Extraction Module - LLM-Based Insight Extraction

This module extracts structured, actionable insights from learning content:
- Key insights and takeaways
- Actionable items and tasks
- Decision frameworks and heuristics
- Cross-references to other topics

Integrates with the learning processor pipeline.

Usage:
    from src.learning.extraction import ActionableExtractor

    extractor = ActionableExtractor(config, chat_engine)
    result = await extractor.extract(content, goal_context)
"""

import json
import logging
import re
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Raised when extraction fails."""

    pass


class ContentType(Enum):
    """Type of content being processed."""

    TRANSCRIPT = "transcript"
    ARTICLE = "article"
    PAPER = "paper"
    VIDEO = "video"
    AUDIO = "audio"
    UNKNOWN = "unknown"


@dataclass
class KeyInsight:
    """A key insight extracted from content."""

    text: str
    category: str
    importance: float  # 0-1
    supporting_evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "category": self.category,
            "importance": self.importance,
            "supporting_evidence": self.supporting_evidence,
        }


@dataclass
class ActionItem:
    """An actionable item extracted from content."""

    text: str
    priority: str  # high, medium, low
    context: str
    steps: List[str] = field(default_factory=list)
    estimated_effort: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "priority": self.priority,
            "context": self.context,
            "steps": self.steps,
            "estimated_effort": self.estimated_effort,
        }


@dataclass
class DecisionFramework:
    """A decision framework or heuristic."""

    condition: str
    action: str
    rationale: str
    applicability: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "condition": self.condition,
            "action": self.action,
            "rationale": self.rationale,
            "applicability": self.applicability,
        }


@dataclass
class CrossReference:
    """A cross-reference to related content."""

    topic: str
    relationship: str  # builds_on, contradicts, extends, related_to
    source_indicator: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "relationship": self.relationship,
            "source_indicator": self.source_indicator,
        }


@dataclass
class ExtractionResult:
    """Result of actionable extraction."""

    key_insights: List[KeyInsight]
    action_items: List[ActionItem]
    decision_frameworks: List[DecisionFramework]
    cross_references: List[CrossReference]
    summary: str
    confidence: float
    content_type: ContentType

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key_insights": [i.to_dict() for i in self.key_insights],
            "action_items": [i.to_dict() for i in self.action_items],
            "decision_frameworks": [d.to_dict() for d in self.decision_frameworks],
            "cross_references": [c.to_dict() for c in self.cross_references],
            "summary": self.summary,
            "confidence": self.confidence,
            "content_type": self.content_type.value,
        }

    def to_simple_dict(self) -> Dict[str, Any]:
        """Convert to simple dict for storage."""
        return {
            "key_insights": [i.text for i in self.key_insights],
            "action_items": [i.text for i in self.action_items],
            "decision_frameworks": [
                f"{f.condition} -> {f.action}" for f in self.decision_frameworks
            ],
            "cross_references": [c.topic for c in self.cross_references],
            "summary": self.summary,
            "confidence": self.confidence,
        }


class ActionableExtractor:
    """
    Extracts actionable insights from content using LLM.

    Features:
    - Structured JSON output
    - Multiple extraction categories
    - Confidence scoring
    - Content type detection
    """

    EXTRACTION_PROMPT = """You are an expert learning analyst. Analyze the following content and extract actionable insights.

CONTENT:
{content}

GOAL CONTEXT: {goal_context}
CONTENT TYPE: {content_type}

Extract insights in the following JSON format. Be thorough and specific:

{{
    "key_insights": [
        {{
            "text": "Specific insight statement",
            "category": "concept|method|principle|finding",
            "importance": 0.0-1.0,
            "supporting_evidence": ["evidence1", "evidence2"]
        }}
    ],
    "action_items": [
        {{
            "text": "Specific actionable item",
            "priority": "high|medium|low",
            "context": "When/where this applies",
            "steps": ["step1", "step2"],
            "estimated_effort": "e.g., 30 minutes"
        }}
    ],
    "decision_frameworks": [
        {{
            "condition": "If [situation]",
            "action": "Then [action]",
            "rationale": "Why this works",
            "applicability": "When to apply"
        }}
    ],
    "cross_references": [
        {{
            "topic": "Related topic",
            "relationship": "builds_on|contradicts|extends|related_to",
            "source_indicator": "Mention in content"
        }}
    ],
    "summary": "2-3 sentence summary of main takeaways",
    "confidence": 0.0-1.0
}}

Output ONLY valid JSON, no other text."""

    SUMMARY_PROMPT = """Create a concise summary of the following content for learning purposes.

CONTENT:
{content}

GOAL: {goal_context}

Provide a 2-3 sentence summary covering:
- Main topic/focus
- Key takeaway
- Practical applicability

Summary:"""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        chat_engine: Optional[Any] = None,
    ):
        """
        Initialize the extractor.

        Args:
            config: Configuration dict
            chat_engine: Chat engine for LLM calls
        """
        self.config = config or {}
        self.chat_engine = chat_engine
        self.max_content_length = self.config.get("max_content_length", 10000)
        self.min_confidence = self.config.get("min_confidence", 0.3)

    def _detect_content_type(self, content: str) -> ContentType:
        """Detect the type of content."""
        content_lower = content.lower()

        # Check for indicators
        if any(word in content_lower for word in ["transcript", "timestamp", "00:"]):
            return ContentType.TRANSCRIPT
        elif any(
            word in content_lower
            for word in ["abstract", "introduction", "methodology", "conclusion"]
        ):
            return ContentType.PAPER
        elif any(word in content_lower for word in ["chapter", "section"]):
            return ContentType.ARTICLE
        elif any(word in content_lower for word in ["video", "watch", "demonstration"]):
            return ContentType.VIDEO
        elif any(word in content_lower for word in ["episode", "podcast", "audio"]):
            return ContentType.AUDIO

        return ContentType.UNKNOWN

    async def extract(
        self,
        content: str,
        goal_context: str = "",
        content_type: Optional[ContentType] = None,
    ) -> ExtractionResult:
        """
        Extract actionable insights from content.

        Args:
            content: The content to analyze
            goal_context: Context about the learning goal
            content_type: Optional content type override

        Returns:
            ExtractionResult with structured insights
        """
        # Detect content type if not provided
        if content_type is None:
            content_type = self._detect_content_type(content)

        # Truncate content if needed
        original_length = len(content)
        if len(content) > self.max_content_length:
            content = content[: self.max_content_length] + "..."

        # Build prompt
        prompt = self.EXTRACTION_PROMPT.format(
            content=content,
            goal_context=goal_context or "General learning",
            content_type=content_type.value,
        )

        # Call LLM
        response = await self._call_llm(prompt)

        if response:
            parsed = self._parse_json_response(response)
            if parsed:
                return self._build_result(parsed, content_type)

        # Fallback if extraction fails
        return self._create_fallback_result(content, goal_context, content_type)

    async def _call_llm(self, prompt: str) -> Optional[str]:
        """Call the chat engine with a prompt."""
        if not self.chat_engine:
            logger.warning("No chat engine available for extraction")
            return None

        try:
            # Try different chat engine interfaces
            if hasattr(self.chat_engine, "generate_async"):
                return await self.chat_engine.generate_async(prompt)

            if hasattr(self.chat_engine, "generate_answer"):
                result = self.chat_engine.generate_answer(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            if callable(self.chat_engine):
                result = self.chat_engine(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            logger.warning("Could not find chat engine method")
            return None

        except Exception as e:
            logger.error(f"Chat engine call failed: {e}")
            return None

    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse JSON from LLM response."""
        if not response:
            return None

        response = response.strip()

        # Try direct parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Try to extract from markdown code block
        code_block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
        if code_block:
            try:
                return json.loads(code_block.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find JSON object
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return None

    def _build_result(
        self,
        parsed: Dict[str, Any],
        content_type: ContentType,
    ) -> ExtractionResult:
        """Build ExtractionResult from parsed JSON."""

        # Parse key insights
        key_insights = []
        for item in parsed.get("key_insights", [])[:5]:
            key_insights.append(
                KeyInsight(
                    text=item.get("text", ""),
                    category=item.get("category", "concept"),
                    importance=item.get("importance", 0.5),
                    supporting_evidence=item.get("supporting_evidence", []),
                )
            )

        # Parse action items
        action_items = []
        for item in parsed.get("action_items", [])[:5]:
            action_items.append(
                ActionItem(
                    text=item.get("text", ""),
                    priority=item.get("priority", "medium"),
                    context=item.get("context", ""),
                    steps=item.get("steps", []),
                    estimated_effort=item.get("estimated_effort"),
                )
            )

        # Parse decision frameworks
        frameworks = []
        for item in parsed.get("decision_frameworks", [])[:3]:
            frameworks.append(
                DecisionFramework(
                    condition=item.get("condition", ""),
                    action=item.get("action", ""),
                    rationale=item.get("rationale", ""),
                    applicability=item.get("applicability", ""),
                )
            )

        # Parse cross references
        cross_refs = []
        for item in parsed.get("cross_references", [])[:3]:
            cross_refs.append(
                CrossReference(
                    topic=item.get("topic", ""),
                    relationship=item.get("relationship", "related_to"),
                    source_indicator=item.get("source_indicator", ""),
                )
            )

        return ExtractionResult(
            key_insights=key_insights,
            action_items=action_items,
            decision_frameworks=frameworks,
            cross_references=cross_refs,
            summary=parsed.get("summary", ""),
            confidence=parsed.get("confidence", 0.5),
            content_type=content_type,
        )

    def _create_fallback_result(
        self,
        content: str,
        goal_context: str,
        content_type: ContentType,
    ) -> ExtractionResult:
        """Create basic extraction result when LLM fails."""

        # Extract sentences as basic insights
        sentences = self._split_sentences(content)

        key_insights = []
        for sent in sentences[:3]:
            key_insights.append(
                KeyInsight(
                    text=sent,
                    category="concept",
                    importance=0.5,
                    supporting_evidence=[],
                )
            )

        return ExtractionResult(
            key_insights=key_insights,
            action_items=[
                ActionItem(
                    text="Review content for actionable items",
                    priority="medium",
                    context=goal_context,
                )
            ],
            decision_frameworks=[],
            cross_references=[],
            summary=content[:200] + "..." if len(content) > 200 else content,
            confidence=0.3,
            content_type=content_type,
        )

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        sentence_endings = r"(?<=[.!?])\s+"
        sentences = re.split(sentence_endings, text)
        return [s.strip() for s in sentences if s.strip()]

    async def extract_summary(
        self,
        content: str,
        goal_context: str = "",
    ) -> str:
        """
        Extract just a summary from content.

        Args:
            content: Content to summarize
            goal_context: Learning goal context

        Returns:
            Summary string
        """
        if len(content) > 5000:
            content = content[:5000] + "..."

        prompt = self.SUMMARY_PROMPT.format(
            content=content,
            goal_context=goal_context or "General learning",
        )

        response = await self._call_llm(prompt)

        if response:
            # Try to extract just the summary
            lines = response.strip().split("\n")
            for line in lines:
                if line.strip() and not line.startswith("Summary:"):
                    return line.strip()
            return response.strip()

        # Fallback
        return content[:200] + "..."

    async def batch_extract(
        self,
        contents: List[str],
        goal_context: str = "",
    ) -> List[ExtractionResult]:
        """
        Extract from multiple content items.

        Args:
            contents: List of content strings
            goal_context: Shared goal context

        Returns:
            List of ExtractionResults
        """
        results = []

        for content in contents:
            result = await self.extract(content, goal_context)
            results.append(result)

        return results


class BatchExtractor:
    """
    Batch extraction with rate limiting and parallel processing.
    """

    def __init__(
        self,
        extractor: ActionableExtractor,
        max_concurrent: int = 3,
    ):
        """
        Initialize batch extractor.

        Args:
            extractor: ActionableExtractor instance
            max_concurrent: Maximum concurrent extractions
        """
        self.extractor = extractor
        self.max_concurrent = max_concurrent

    async def extract_batch(
        self,
        items: List[Dict[str, str]],
        goal_context: str = "",
    ) -> List[ExtractionResult]:
        """
        Extract from a batch of items.

        Args:
            items: List of dicts with 'content' and optional 'goal_context'
            goal_context: Default goal context

        Returns:
            List of ExtractionResults
        """
        import asyncio

        results = []
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def extract_with_limit(item: Dict[str, str]) -> ExtractionResult:
            async with semaphore:
                content = item.get("content", "")
                context = item.get("goal_context", goal_context)
                return await self.extractor.extract(content, context)

        tasks = [extract_with_limit(item) for item in items]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        valid_results = []
        for r in results:
            if isinstance(r, ExtractionResult):
                valid_results.append(r)
            else:
                logger.error(f"Batch extraction failed: {r}")

        return valid_results
