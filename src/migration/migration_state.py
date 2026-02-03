"""
Migration State Management for Phoenix Migration System
Version: 1.0
Description: Persistent state tracking for database migrations
"""

import json
import logging
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MigrationStatus(Enum):
    """Migration status states."""

    IDLE = "idle"
    CHECKING = "checking"
    BACKING_UP = "backing_up"
    MIGRATING = "migrating"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"


@dataclass
class MigrationProgress:
    """Tracks progress of an ongoing migration."""

    status: MigrationStatus = MigrationStatus.IDLE
    current_file: str = ""
    files_processed: int = 0
    total_files: int = 0
    progress_percent: float = 0.0
    start_time: Optional[str] = None
    eta_seconds: Optional[int] = None
    current_model: str = ""
    target_model: str = ""
    error_message: Optional[str] = None
    failed_files: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "current_file": self.current_file,
            "files_processed": self.files_processed,
            "total_files": self.total_files,
            "progress_percent": round(self.progress_percent, 2),
            "start_time": self.start_time,
            "eta_seconds": self.eta_seconds,
            "current_model": self.current_model,
            "target_model": self.target_model,
            "error_message": self.error_message,
            "failed_files": self.failed_files,
        }


@dataclass
class MigrationState:
    """
    Persistent state for tracking migrations across restarts.

    Attributes:
        embedding_model_name: Name of the embedding model used to build current DB
        embedding_model_fingerprint: Hash/fingerprint of the model files
        migration_version: Schema version of the migration system
        last_migration_timestamp: ISO timestamp of last completed migration
        last_migration_status: Status of the last migration attempt
        collection_fingerprints: Dict mapping collection names to their fingerprints
        migration_needed: Flag indicating if migration is required
        read_only_mode: Flag indicating system is in read-only mode
        last_check_timestamp: When migration need was last checked
    """

    embedding_model_name: str = ""
    embedding_model_fingerprint: str = ""
    migration_version: str = "1.0.0"
    last_migration_timestamp: Optional[str] = None
    last_migration_status: str = "never_run"
    collection_fingerprints: Dict[str, str] = field(default_factory=dict)
    migration_needed: bool = False
    read_only_mode: bool = False
    last_check_timestamp: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary for JSON serialization."""
        return {
            "embedding_model_name": self.embedding_model_name,
            "embedding_model_fingerprint": self.embedding_model_fingerprint,
            "migration_version": self.migration_version,
            "last_migration_timestamp": self.last_migration_timestamp,
            "last_migration_status": self.last_migration_status,
            "collection_fingerprints": self.collection_fingerprints,
            "migration_needed": self.migration_needed,
            "read_only_mode": self.read_only_mode,
            "last_check_timestamp": self.last_check_timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MigrationState":
        """Create state instance from dictionary."""
        return cls(
            embedding_model_name=data.get("embedding_model_name", ""),
            embedding_model_fingerprint=data.get("embedding_model_fingerprint", ""),
            migration_version=data.get("migration_version", "1.0.0"),
            last_migration_timestamp=data.get("last_migration_timestamp"),
            last_migration_status=data.get("last_migration_status", "never_run"),
            collection_fingerprints=data.get("collection_fingerprints", {}),
            migration_needed=data.get("migration_needed", False),
            read_only_mode=data.get("read_only_mode", False),
            last_check_timestamp=data.get("last_check_timestamp"),
        )


class MigrationStateManager:
    """
    Manages persistence of migration state to disk.
    Handles atomic save operations and state locking.
    """

    def __init__(self, state_file_path: str = "data/migration_state.json"):
        self.state_file_path = Path(state_file_path)
        self._ensure_directory()
        self._current_progress: Optional[MigrationProgress] = None

    def _ensure_directory(self):
        """Ensure the state file directory exists."""
        self.state_file_path.parent.mkdir(parents=True, exist_ok=True)

    def load_state(self) -> MigrationState:
        """
        Load migration state from disk.
        Returns default state if file doesn't exist.
        """
        if not self.state_file_path.exists():
            logger.info(
                f"Migration state file not found at {self.state_file_path}, creating default state"
            )
            default_state = MigrationState()
            self.save_state(default_state)
            return default_state

        try:
            with open(self.state_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            state = MigrationState.from_dict(data)
            logger.debug(
                f"Loaded migration state: model={state.embedding_model_name}, needed={state.migration_needed}"
            )
            return state
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error(
                f"Failed to parse migration state file: {e}. Creating new state."
            )
            default_state = MigrationState()
            self.save_state(default_state)
            return default_state
        except Exception as e:
            logger.error(
                f"Unexpected error loading migration state: {e}. Creating new state."
            )
            default_state = MigrationState()
            self.save_state(default_state)
            return default_state

    def save_state(self, state: MigrationState) -> bool:
        """
        Save migration state to disk atomically.
        Uses temp file + rename pattern for atomicity.
        """
        try:
            temp_file = self.state_file_path.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(state.to_dict(), f, indent=2, ensure_ascii=False)

            # Atomic rename on most filesystems
            temp_file.replace(self.state_file_path)
            logger.debug(f"Saved migration state to {self.state_file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to save migration state: {e}")
            return False

    def update_state(self, **kwargs) -> MigrationState:
        """
        Load state, update fields, and save atomically.
        Returns the updated state.
        """
        state = self.load_state()

        for key, value in kwargs.items():
            if hasattr(state, key):
                setattr(state, key, value)
            else:
                logger.warning(f"Attempted to set unknown migration state field: {key}")

        self.save_state(state)
        return state

    def set_migration_needed(
        self, current_model: str, target_model: str
    ) -> MigrationState:
        """Mark that migration is needed and set read-only mode."""
        return self.update_state(
            migration_needed=True,
            read_only_mode=True,
            last_check_timestamp=datetime.now().isoformat(),
        )

    def clear_migration_needed(self) -> MigrationState:
        """Clear migration needed flag after successful migration."""
        return self.update_state(
            migration_needed=False,
            read_only_mode=False,
            last_migration_timestamp=datetime.now().isoformat(),
            last_migration_status="completed",
        )

    def set_migration_failed(self, error_message: str) -> MigrationState:
        """Mark migration as failed."""
        return self.update_state(
            migration_needed=True,  # Still needed, just failed
            read_only_mode=True,
            last_migration_status=f"failed: {error_message}",
            last_check_timestamp=datetime.now().isoformat(),
        )

    def get_progress(self) -> Optional[MigrationProgress]:
        """Get current migration progress (volatile, not persisted)."""
        return self._current_progress

    def update_progress(self, progress: MigrationProgress):
        """Update current migration progress (volatile, not persisted)."""
        self._current_progress = progress

    def clear_progress(self):
        """Clear current progress tracking."""
        self._current_progress = None

    def is_locked(self, lock_file_path: str = "data/migration.lock") -> bool:
        """Check if a migration lock file exists."""
        return Path(lock_file_path).exists()

    def acquire_lock(self, lock_file_path: str = "data/migration.lock") -> bool:
        """
        Attempt to acquire migration lock.
        Returns True if lock acquired, False if already locked.
        """
        lock_path = Path(lock_file_path)
        if lock_path.exists():
            try:
                # Check if lock is stale (older than 1 hour)
                lock_mtime = datetime.fromtimestamp(lock_path.stat().st_mtime)
                if (datetime.now() - lock_mtime).total_seconds() > 3600:
                    logger.warning("Found stale migration lock, removing it")
                    lock_path.unlink()
                else:
                    logger.warning("Migration already in progress (lock file exists)")
                    return False
            except Exception as e:
                logger.error(f"Error checking lock file: {e}")
                return False

        try:
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with open(lock_path, "w") as f:
                f.write(datetime.now().isoformat())
            logger.info("Acquired migration lock")
            return True
        except Exception as e:
            logger.error(f"Failed to create lock file: {e}")
            return False

    def release_lock(self, lock_file_path: str = "data/migration.lock") -> bool:
        """Release migration lock."""
        lock_path = Path(lock_file_path)
        try:
            if lock_path.exists():
                lock_path.unlink()
                logger.info("Released migration lock")
            return True
        except Exception as e:
            logger.error(f"Failed to release lock file: {e}")
            return False

    def check_migration_needed(
        self, current_model_name: str, current_model_fingerprint: str
    ) -> bool:
        """
        Check if migration is needed by comparing stored state with current model.

        Args:
            current_model_name: The embedding model name from config
            current_model_fingerprint: Fingerprint of the current model

        Returns:
            True if migration needed, False if current DB is compatible
        """
        state = self.load_state()

        # If no previous state, migration needed (first run)
        if not state.embedding_model_name:
            logger.info(
                "No previous migration state found, migration needed for initial setup"
            )
            return True

        # Check if model name changed
        if state.embedding_model_name != current_model_name:
            logger.warning(
                f"Migration needed: Model changed from '{state.embedding_model_name}' "
                f"to '{current_model_name}'"
            )
            return True

        # Check if model fingerprint changed (same name, different files)
        if state.embedding_model_fingerprint != current_model_fingerprint:
            logger.warning(
                f"Migration needed: Model fingerprint changed for '{current_model_name}'"
            )
            return True

        logger.info("No migration needed - current model matches stored state")
        return False


# Convenience functions for direct usage
def load_migration_state(
    state_file_path: str = "data/migration_state.json",
) -> MigrationState:
    """Load migration state from disk."""
    manager = MigrationStateManager(state_file_path)
    return manager.load_state()


def save_migration_state(
    state: MigrationState, state_file_path: str = "data/migration_state.json"
) -> bool:
    """Save migration state to disk."""
    manager = MigrationStateManager(state_file_path)
    return manager.save_state(state)
