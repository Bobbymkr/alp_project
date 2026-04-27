"""Evaluation models for the learning system."""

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
    UniqueConstraint,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship

from src.learning.model_defs.base import Base, utc_now
from src.learning.model_defs.states import EvaluationStatus


class EvaluationSession(Base):
    """Evaluation session for a goal."""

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

    created_at = Column(DateTime(timezone=True), default=utc_now)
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
