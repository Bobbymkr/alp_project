"""Processing pipeline models for the learning system."""

from typing import Any, Dict
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship

from src.learning.model_defs.base import Base, utc_now
from src.learning.model_defs.states import JobStatus, SourceType


class ProcessingJob(Base):
    """Processing job with detailed state tracking."""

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

    created_at = Column(DateTime(timezone=True), default=utc_now)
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

    def start(self) -> None:
        """Mark job as started."""
        self.status = JobStatus.PROCESSING
        self.started_at = utc_now()

    def update_status(self, new_status: JobStatus) -> None:
        """Update job status."""
        self.status = new_status

    def complete(self, processing_time: float | None = None) -> None:
        """Mark job as completed."""
        self.status = JobStatus.COMPLETED
        self.completed_at = utc_now()
        if processing_time:
            self.processing_time_seconds = processing_time

    def fail(self, error: str) -> None:
        """Mark job as failed, potentially for retry."""
        self.attempt_count += 1
        self.last_error = error
        self.last_error_at = utc_now()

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
    """Learned resource with minimal stored data."""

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
    learned_at = Column(DateTime(timezone=True), default=utc_now)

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
