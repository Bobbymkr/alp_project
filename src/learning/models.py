"""
SQLAlchemy Models for ALP Learning Module

This module defines the database schema for the autonomous learning system.
All models use async SQLAlchemy with SQLite (upgradable to PostgreSQL).

Design Principles:
- Immutable IDs (UUIDs)
- Explicit state machines via Enums
- JSON for flexible fields (insights, topics)
- Timestamps for audit trails
- Cascading deletes where appropriate
- Check constraints for data integrity

Tables:
- goals: Learning goals with progress tracking
- goal_decompositions: LLM-generated sub-topics and queries
- approved_sources: Trusted content sources
- discovered_resources: Resources found during discovery
- resource_goal_mapping: Many-to-many relationship
- processing_jobs: Async job tracking
- learned_resources: Minimal metadata (zero-retention)
- evaluation_sessions: Benchmark evaluation results
- benchmark_questions: Individual evaluation questions
"""

from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4
import enum

from sqlalchemy import (
    Column,
    String,
    Text,
    DateTime,
    Boolean,
    Integer,
    Numeric,
    ForeignKey,
    Enum as SQLEnum,
    CheckConstraint,
    Index,
    UniqueConstraint,
    event,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.ext.asyncio import AsyncAttrs

Base = declarative_base(cls=AsyncAttrs)


class GoalStatus(str, enum.Enum):
    """State machine for goal lifecycle.

    Valid transitions:
    - active -> paused (user action)
    - active -> completed (evaluation passed)
    - active -> failed (deadline passed or evaluation failed)
    - paused -> active (user action)
    - paused -> failed (deadline passed)
    """

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceType(str, enum.Enum):
    """Types of approved content sources."""

    ARXIV_CATEGORY = "arxiv_category"
    ARXIV_AUTHOR = "arxiv_author"
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_PLAYLIST = "youtube_playlist"
    PODCAST_RSS = "podcast_rss"
    BLOG_RSS = "blog_rss"
    WEB_DOMAIN = "web_domain"
    MANUAL_UPLOAD = "manual_upload"


class ResourceStatus(str, enum.Enum):
    """State machine for resource lifecycle.

    Valid transitions:
    - discovered -> pending_approval (not from approved source)
    - discovered -> auto_approved (from approved source with auto_learn)
    - pending_approval -> approved (user action)
    - pending_approval -> rejected (user action)
    - approved -> processing (worker picked up)
    - auto_approved -> processing (worker picked up)
    - processing -> learned (success)
    - processing -> failed (error)
    - learned -> archived (cleanup)
    """

    DISCOVERED = "discovered"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    AUTO_APPROVED = "auto_approved"
    PROCESSING = "processing"
    LEARNED = "learned"
    ARCHIVED = "archived"
    REJECTED = "rejected"
    FAILED = "failed"


class JobStatus(str, enum.Enum):
    """State machine for processing jobs.

    Granular states for progress tracking:
    - queued: Waiting for worker
    - processing: General processing
    - transcribing: Whisper transcription (audio/video)
    - extracting: Text extraction (PDF)
    - chunking: Semantic chunking
    - embedding: Generating embeddings
    - extracting_insights: LLM insight extraction
    - deleting_raw: Zero-retention cleanup
    - completed: Success
    - failed: Error (may retry)
    - cancelled: User cancelled
    - dead_letter: Max retries exceeded
    """

    QUEUED = "queued"
    PROCESSING = "processing"
    TRANSCRIBING = "transcribing"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    EXTRACTING_INSIGHTS = "extracting_insights"
    DELETING_RAW = "deleting_raw"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DEAD_LETTER = "dead_letter"


class EvaluationStatus(str, enum.Enum):
    """State machine for evaluation sessions."""

    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class Goal(Base):
    """Learning goal with deadline and progress tracking.

    A goal represents what the user wants to learn. It gets decomposed
    into sub-topics and search queries by the LLM, then resources are
    discovered, processed, and evaluated.
    """

    __tablename__ = "goals"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    description = Column(Text, nullable=False)
    deadline = Column(DateTime(timezone=True), nullable=False)
    status = Column(
        SQLEnum(GoalStatus), nullable=False, default=GoalStatus.ACTIVE, index=True
    )
    domains = Column(JSON, nullable=False, default=list)

    progress_percent = Column(Numeric(5, 2), default=0.0)
    resources_consumed = Column(Integer, default=0)
    resources_total = Column(Integer, default=0)

    key_insights = Column(JSON, default=list)
    action_items = Column(JSON, default=list)

    last_evaluation_score = Column(Numeric(5, 2), nullable=True)
    evaluation_passed = Column(Boolean, default=False)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100", name="valid_progress"
        ),
        CheckConstraint("deadline > created_at", name="future_deadline"),
        Index("idx_goals_status_deadline", "status", "deadline"),
    )

    decomposition = relationship(
        "GoalDecomposition", back_populates="goal", uselist=False, lazy="raise"
    )
    resource_mappings = relationship(
        "ResourceGoalMapping", back_populates="goal", lazy="raise"
    )
    jobs = relationship("ProcessingJob", back_populates="goal", lazy="raise")
    learned_resources = relationship(
        "LearnedResource", back_populates="goal", lazy="raise"
    )
    evaluations = relationship("EvaluationSession", back_populates="goal", lazy="raise")

    @property
    def goal_id(self) -> str:
        return self.id

    def days_remaining(self) -> int:
        """Calculate days until deadline."""
        if self.deadline:
            delta = self.deadline - datetime.now(timezone.utc)
            return max(0, delta.days)
        return 0

    def is_overdue(self) -> bool:
        """Check if goal is past deadline."""
        return datetime.now(timezone.utc) > self.deadline if self.deadline else False

    def can_transition_to(self, new_status: GoalStatus) -> bool:
        """Check if state transition is valid."""
        valid_transitions = {
            GoalStatus.ACTIVE: {
                GoalStatus.PAUSED,
                GoalStatus.COMPLETED,
                GoalStatus.FAILED,
            },
            GoalStatus.PAUSED: {GoalStatus.ACTIVE, GoalStatus.FAILED},
            GoalStatus.COMPLETED: set(),
            GoalStatus.FAILED: set(),
        }
        return new_status in valid_transitions.get(self.status, set())

    def mark_completed(self):
        """Mark goal as completed."""
        if self.can_transition_to(GoalStatus.COMPLETED):
            self.status = GoalStatus.COMPLETED
            self.completed_at = datetime.now(timezone.utc)
            self.progress_percent = 100.0

    def mark_failed(self):
        """Mark goal as failed."""
        if self.can_transition_to(GoalStatus.FAILED):
            self.status = GoalStatus.FAILED
            self.completed_at = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "description": self.description,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "status": self.status.value if self.status else None,
            "domains": self.domains or [],
            "progress_percent": float(self.progress_percent)
            if self.progress_percent
            else 0.0,
            "resources_consumed": self.resources_consumed or 0,
            "resources_total": self.resources_total or 0,
            "key_insights": self.key_insights or [],
            "action_items": self.action_items or [],
            "last_evaluation_score": float(self.last_evaluation_score)
            if self.last_evaluation_score
            else None,
            "evaluation_passed": self.evaluation_passed,
            "days_remaining": self.days_remaining(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class GoalDecomposition(Base):
    """LLM-generated breakdown of a learning goal.

    Created by GoalDecomposer using the local LLM. Contains:
    - sub_topics: Specific topics to learn
    - search_queries: Queries for finding resources
    - priority_order: Learning sequence
    """

    __tablename__ = "goal_decompositions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    goal_id = Column(
        String(36),
        ForeignKey("goals.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    sub_topics = Column(JSON, nullable=False)
    search_queries = Column(JSON, nullable=False)
    priority_order = Column(JSON, nullable=True)
    estimated_resources = Column(Integer, nullable=True)
    reasoning = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    goal = relationship("Goal", back_populates="decomposition", lazy="raise")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "goal_id": self.goal_id,
            "sub_topics": self.sub_topics or [],
            "search_queries": self.search_queries or [],
            "priority_order": self.priority_order or [],
            "estimated_resources": self.estimated_resources,
            "reasoning": self.reasoning,
        }


class ApprovedSource(Base):
    """Pre-approved source for automatic learning.

    Sources with auto_learn=True will have their resources
    automatically approved without user intervention.
    """

    __tablename__ = "approved_sources"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_type = Column(SQLEnum(SourceType), nullable=False, index=True)
    name = Column(Text, nullable=False)
    identifier = Column(Text, nullable=False)
    trust_score = Column(Numeric(3, 2), default=0.80)
    auto_learn = Column(Boolean, default=True)
    domains = Column(JSON, nullable=False, default=list)

    last_crawled_at = Column(DateTime(timezone=True), nullable=True)
    crawl_error_count = Column(Integer, default=0)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        CheckConstraint("trust_score >= 0 AND trust_score <= 1", name="valid_trust"),
        UniqueConstraint("source_type", "identifier", name="unique_source"),
    )

    resources = relationship(
        "DiscoveredResource", back_populates="approved_source", lazy="raise"
    )

    @property
    def source_id(self) -> str:
        return self.id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_type": self.source_type.value if self.source_type else None,
            "name": self.name,
            "identifier": self.identifier,
            "trust_score": float(self.trust_score) if self.trust_score else 0.8,
            "auto_learn": self.auto_learn,
            "domains": self.domains or [],
            "last_crawled_at": self.last_crawled_at.isoformat()
            if self.last_crawled_at
            else None,
        }


class DiscoveredResource(Base):
    """Resource found during discovery phase.

    Resources start as 'discovered' and move through the approval
    queue before being processed.
    """

    __tablename__ = "discovered_resources"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_type = Column(SQLEnum(SourceType), nullable=False, index=True)
    title = Column(Text, nullable=False)
    author_or_channel = Column(Text, nullable=False)
    url = Column(Text, nullable=False, unique=True)
    description = Column(Text, nullable=True)

    relevance_score = Column(Numeric(5, 2), nullable=True)
    matched_queries = Column(JSON, nullable=True)
    from_approved_source = Column(Boolean, default=False)
    approved_source_id = Column(
        String(36), ForeignKey("approved_sources.id"), nullable=True
    )

    status = Column(
        SQLEnum(ResourceStatus),
        nullable=False,
        default=ResourceStatus.DISCOVERED,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    approved_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "relevance_score >= 0 AND relevance_score <= 1", name="valid_relevance"
        ),
        Index("idx_resources_status_created", "status", "created_at"),
    )

    approved_source = relationship(
        "ApprovedSource", back_populates="resources", lazy="raise"
    )
    goal_mappings = relationship(
        "ResourceGoalMapping", back_populates="resource", lazy="raise"
    )
    jobs = relationship("ProcessingJob", back_populates="resource", lazy="raise")
    learned = relationship(
        "LearnedResource",
        back_populates="original_resource",
        uselist=False,
        lazy="raise",
    )

    @property
    def resource_id(self) -> str:
        return self.id

    def approve(self, auto: bool = False):
        """Approve this resource for processing."""
        self.status = ResourceStatus.AUTO_APPROVED if auto else ResourceStatus.APPROVED
        self.approved_at = datetime.now(timezone.utc)

    def reject(self):
        """Reject this resource."""
        self.status = ResourceStatus.REJECTED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_type": self.source_type.value if self.source_type else None,
            "title": self.title,
            "author_or_channel": self.author_or_channel,
            "url": self.url,
            "description": self.description,
            "relevance_score": float(self.relevance_score)
            if self.relevance_score
            else None,
            "status": self.status.value if self.status else None,
            "from_approved_source": self.from_approved_source,
        }


class ResourceGoalMapping(Base):
    """Maps resources to goals (many-to-many)."""

    __tablename__ = "resource_goal_mapping"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    resource_id = Column(
        String(36),
        ForeignKey("discovered_resources.id", ondelete="CASCADE"),
        nullable=False,
    )
    goal_id = Column(
        String(36), ForeignKey("goals.id", ondelete="CASCADE"), nullable=False
    )
    relevance_to_goal = Column(Numeric(5, 2), nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint("resource_id", "goal_id", name="unique_resource_goal"),
    )

    resource = relationship(
        "DiscoveredResource", back_populates="goal_mappings", lazy="raise"
    )
    goal = relationship("Goal", back_populates="resource_mappings", lazy="raise")


class ProcessingJob(Base):
    """Processing job with detailed state tracking.

    Jobs progress through granular states for observability.
    Failed jobs retry up to max_attempts before going to dead_letter.
    """

    __tablename__ = "processing_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    resource_id = Column(
        String(36),
        ForeignKey("discovered_resources.id", ondelete="CASCADE"),
        nullable=False,
    )
    goal_id = Column(
        String(36), ForeignKey("goals.id", ondelete="CASCADE"), nullable=False
    )

    status = Column(
        SQLEnum(JobStatus), nullable=False, default=JobStatus.QUEUED, index=True
    )
    job_type = Column(Text, nullable=False)
    priority = Column(Integer, default=5)

    whisper_model_used = Column(Text, nullable=True)
    chunks_created = Column(Integer, default=0)
    insights_extracted = Column(Integer, default=0)
    processing_time_seconds = Column(Numeric(10, 2), nullable=True)

    attempt_count = Column(Integer, default=0)
    max_attempts = Column(Integer, default=3)
    last_error = Column(Text, nullable=True)
    last_error_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("priority >= 1 AND priority <= 10", name="valid_priority"),
        Index("idx_jobs_queue", "status", "priority", "created_at"),
    )

    resource = relationship("DiscoveredResource", back_populates="jobs", lazy="raise")
    goal = relationship("Goal", back_populates="jobs", lazy="raise")

    @property
    def job_id(self) -> str:
        return self.id

    def should_retry(self) -> bool:
        """Check if job should be retried."""
        return self.attempt_count < self.max_attempts

    def start(self):
        """Mark job as started."""
        self.status = JobStatus.PROCESSING
        self.started_at = datetime.now(timezone.utc)

    def update_status(self, new_status: JobStatus):
        """Update job status."""
        self.status = new_status

    def complete(self, processing_time: float = None):
        """Mark job as completed."""
        self.status = JobStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        if processing_time:
            self.processing_time_seconds = processing_time

    def fail(self, error: str):
        """Mark job as failed, potentially for retry."""
        self.attempt_count += 1
        self.last_error = error
        self.last_error_at = datetime.now(timezone.utc)

        if self.should_retry():
            self.status = JobStatus.QUEUED
        else:
            self.status = JobStatus.DEAD_LETTER

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "resource_id": self.resource_id,
            "goal_id": self.goal_id,
            "status": self.status.value if self.status else None,
            "job_type": self.job_type,
            "priority": self.priority,
            "attempt_count": self.attempt_count,
            "chunks_created": self.chunks_created,
            "insights_extracted": self.insights_extracted,
            "last_error": self.last_error,
        }


class LearnedResource(Base):
    """Learned resource with minimal stored data (zero-retention).

    Only stores:
    - Metadata (title, author, URL)
    - Extracted insights (key_insights, action_items, decision_frameworks)
    - Processing metrics

    Raw content and transcripts are deleted after processing.
    """

    __tablename__ = "learned_resources"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    original_resource_id = Column(
        String(36),
        ForeignKey("discovered_resources.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    goal_id = Column(
        String(36), ForeignKey("goals.id", ondelete="CASCADE"), nullable=False
    )

    source_type = Column(SQLEnum(SourceType), nullable=False)
    title = Column(Text, nullable=False)
    author_or_channel = Column(Text, nullable=False)
    url = Column(Text, nullable=False)

    processing_time_seconds = Column(Numeric(10, 2), nullable=True)
    learned_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    key_insights = Column(JSON, nullable=False)
    action_items = Column(JSON, nullable=False)
    decision_frameworks = Column(JSON, nullable=False)
    cross_references = Column(JSON, default=list)

    evaluation_score = Column(Numeric(5, 2), nullable=True)
    evaluation_passed = Column(Boolean, default=False)

    raw_content_deleted = Column(Boolean, default=True)
    transcript_deleted = Column(Boolean, default=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    original_resource = relationship(
        "DiscoveredResource", back_populates="learned", lazy="raise"
    )
    goal = relationship("Goal", back_populates="learned_resources", lazy="raise")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "author_or_channel": self.author_or_channel,
            "url": self.url,
            "key_insights": self.key_insights or [],
            "action_items": self.action_items or [],
            "decision_frameworks": self.decision_frameworks or [],
            "learned_at": self.learned_at.isoformat() if self.learned_at else None,
        }


class EvaluationSession(Base):
    """Evaluation session for a goal.

    Evaluates learning through benchmark questions:
    - Recall: Can you remember the facts?
    - Comprehension: Can you explain the concepts?
    - Application: Can you apply the knowledge?
    """

    __tablename__ = "evaluation_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    goal_id = Column(
        String(36), ForeignKey("goals.id", ondelete="CASCADE"), nullable=False
    )
    benchmark_id = Column(String(36), nullable=False)

    status = Column(
        SQLEnum(EvaluationStatus), nullable=False, default=EvaluationStatus.CREATED
    )

    overall_score = Column(Numeric(5, 2), nullable=True)
    recall_score = Column(Numeric(5, 2), nullable=True)
    comprehension_score = Column(Numeric(5, 2), nullable=True)
    application_score = Column(Numeric(5, 2), nullable=True)
    passed = Column(Boolean, nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 1)",
            name="valid_overall",
        ),
        Index("idx_eval_goal", "goal_id"),
    )

    goal = relationship("Goal", back_populates="evaluations", lazy="raise")
    questions = relationship(
        "BenchmarkQuestion",
        back_populates="session",
        lazy="raise",
        order_by="BenchmarkQuestion.order_index",
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "goal_id": self.goal_id,
            "status": self.status.value if self.status else None,
            "overall_score": float(self.overall_score) if self.overall_score else None,
            "recall_score": float(self.recall_score) if self.recall_score else None,
            "comprehension_score": float(self.comprehension_score)
            if self.comprehension_score
            else None,
            "application_score": float(self.application_score)
            if self.application_score
            else None,
            "passed": self.passed,
        }


class BenchmarkQuestion(Base):
    """Question in an evaluation session."""

    __tablename__ = "benchmark_questions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id = Column(
        String(36),
        ForeignKey("evaluation_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    question = Column(Text, nullable=False)
    expected_topics = Column(JSON, nullable=False)
    expected_actionables = Column(JSON, nullable=False)
    difficulty = Column(Text, nullable=False, default="comprehension")
    order_index = Column(Integer, nullable=False)

    alp_answer = Column(Text, nullable=True)
    topics_covered = Column(JSON, default=list)
    topics_missing = Column(JSON, default=list)
    actionables_found = Column(JSON, default=list)
    confidence_score = Column(Numeric(5, 2), nullable=True)
    answered_correctly = Column(Boolean, nullable=True)

    answered_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("session_id", "order_index", name="unique_question_order"),
    )

    session = relationship(
        "EvaluationSession", back_populates="questions", lazy="raise"
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "question": self.question,
            "difficulty": self.difficulty,
            "order_index": self.order_index,
            "alp_answer": self.alp_answer,
            "topics_covered": self.topics_covered or [],
            "topics_missing": self.topics_missing or [],
            "answered_correctly": self.answered_correctly,
        }


class DeletionLog(Base):
    """Audit log for content deletion (zero-retention verification)."""

    __tablename__ = "deletion_log"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    resource_id = Column(String(36), nullable=False)
    deleted_paths = Column(JSON, nullable=False)
    deleted_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    deletion_reason = Column(Text, default="zero_retention_policy")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "resource_id": self.resource_id,
            "deleted_paths": self.deleted_paths or [],
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "deletion_reason": self.deletion_reason,
        }
