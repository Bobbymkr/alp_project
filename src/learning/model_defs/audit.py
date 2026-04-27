"""Audit and retention verification models."""

from typing import Any, Dict
from uuid import uuid4

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.dialects.sqlite import JSON

from src.learning.model_defs.base import Base, utc_now


class DeletionLog(Base):
    """Audit log for content deletion."""

    __tablename__ = "deletion_log"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    resource_id = Column(String(36), nullable=False)
    deleted_paths = Column(JSON, nullable=False)
    deleted_at = Column(DateTime(timezone=True), default=utc_now)
    deletion_reason = Column(Text, default="zero_retention_policy")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "resource_id": self.resource_id,
            "deleted_paths": self.deleted_paths or [],
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "deletion_reason": self.deletion_reason,
        }
