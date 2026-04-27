"""Goal-oriented learning models."""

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
from src.learning.model_defs.states import GoalStatus


class Goal(Base):
    """Learning goal with deadline and progress tracking."""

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

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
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
            delta = self.deadline - utc_now()
            return max(0, delta.days)
        return 0

    def is_overdue(self) -> bool:
        """Check if goal is past deadline."""
        return utc_now() > self.deadline if self.deadline else False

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

    def mark_completed(self) -> None:
        """Mark goal as completed."""
        if self.can_transition_to(GoalStatus.COMPLETED):
            self.status = GoalStatus.COMPLETED
            self.completed_at = utc_now()
            self.progress_percent = 100.0

    def mark_failed(self) -> None:
        """Mark goal as failed."""
        if self.can_transition_to(GoalStatus.FAILED):
            self.status = GoalStatus.FAILED
            self.completed_at = utc_now()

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
    """LLM-generated breakdown of a learning goal."""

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
    created_at = Column(DateTime(timezone=True), default=utc_now)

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
