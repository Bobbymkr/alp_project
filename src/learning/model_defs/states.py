"""Enum state machines for the learning data model."""

import enum

from src.source_taxonomy import DiscoverySourceType


class GoalStatus(str, enum.Enum):
    """State machine for goal lifecycle."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


SourceType = DiscoverySourceType
ResourceOriginType = DiscoverySourceType


class ResourceStatus(str, enum.Enum):
    """State machine for resource lifecycle."""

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
    """State machine for processing jobs."""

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
