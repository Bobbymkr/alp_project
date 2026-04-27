"""
Result types for the Phoenix migration system.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class MigrationResult:
    """Result of a migration operation."""

    success: bool
    message: str
    documents_processed: int = 0
    time_elapsed_seconds: float = 0.0
    old_model: str = ""
    new_model: str = ""
    backup_location: str = ""
    failed_files: List[str] = field(default_factory=list)
    validation_passed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "message": self.message,
            "documents_processed": self.documents_processed,
            "time_elapsed_seconds": round(self.time_elapsed_seconds, 2),
            "old_model": self.old_model,
            "new_model": self.new_model,
            "backup_location": self.backup_location,
            "failed_files": self.failed_files,
            "validation_passed": self.validation_passed,
        }
