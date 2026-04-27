"""Source and discovery resource models."""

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
from src.learning.model_defs.states import ResourceStatus, SourceType


class ApprovedSource(Base):
    """Pre-approved source for automatic learning."""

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
    created_at = Column(DateTime(timezone=True), default=utc_now)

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
    """Resource found during discovery phase."""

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

    created_at = Column(DateTime(timezone=True), default=utc_now)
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

    def approve(self, auto: bool = False) -> None:
        """Approve this resource for processing."""
        self.status = ResourceStatus.AUTO_APPROVED if auto else ResourceStatus.APPROVED
        self.approved_at = utc_now()

    def reject(self) -> None:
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
    """Maps resources to goals."""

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
    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        UniqueConstraint("resource_id", "goal_id", name="unique_resource_goal"),
    )

    resource = relationship(
        "DiscoveredResource", back_populates="goal_mappings", lazy="raise"
    )
    goal = relationship("Goal", back_populates="resource_mappings", lazy="raise")
