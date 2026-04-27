"""Compatibility facade for the split learning SQLAlchemy models."""

from src.learning.model_defs import (
    ApprovedSource,
    Base,
    BenchmarkQuestion,
    DeletionLog,
    DiscoveredResource,
    EvaluationSession,
    EvaluationStatus,
    Goal,
    GoalDecomposition,
    GoalStatus,
    JobStatus,
    LearnedResource,
    ProcessingJob,
    ResourceGoalMapping,
    ResourceStatus,
    SourceType,
)

__all__ = [
    "ApprovedSource",
    "Base",
    "BenchmarkQuestion",
    "DeletionLog",
    "DiscoveredResource",
    "EvaluationSession",
    "EvaluationStatus",
    "Goal",
    "GoalDecomposition",
    "GoalStatus",
    "JobStatus",
    "LearnedResource",
    "ProcessingJob",
    "ResourceGoalMapping",
    "ResourceStatus",
    "SourceType",
]
