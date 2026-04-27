"""
Migration Manager for Phoenix Migration System
Version: 1.0
Description: Core orchestration logic for automatic database migration
"""

import logging
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

try:
    import torch

    TORCH_AVAILABLE = True
except ImportError:
    torch = None
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not available - GPU memory management disabled")

from src.migration.migration_backup import (
    cleanup_old_backups,
    create_backup,
    find_latest_backup,
    log_failed_files,
    rollback_to_backup,
)
from src.migration.migration_execution import (
    atomic_collection_swap,
    build_model_fingerprint,
    cleanup_memory,
    reingest_all,
    validate_migration,
    validate_source_files,
)
from src.migration.migration_result import MigrationResult
from src.migration.migration_state import (
    MigrationProgress,
    MigrationStateManager,
    MigrationStatus,
)
from src.utils import load_config


class MigrationManager:
    """
    Manages automatic database migration when embedding models change.

    This class orchestrates the entire migration workflow:
    1. Detect model changes
    2. Validate source files exist
    3. Create safety backup
    4. Re-ingest with new model (atomic swap)
    5. Validate results
    6. Update state

    All operations are safe, atomic, and recoverable.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize migration manager with configuration.

        Args:
            config: Configuration dict. If None, loads from config.yaml
        """
        self.config = config or load_config()
        self.migration_config = self.config.get("migration", {})

        # Paths
        self.db_path = self.config.get("chromadb", {}).get(
            "persist_directory", "data/chroma_db"
        )
        self.state_file = self.migration_config.get(
            "state_file", "data/migration_state.json"
        )
        self.lock_file = self.migration_config.get("lock_file", "data/migration.lock")
        self.failed_files_log = self.migration_config.get(
            "failed_files_log", "logs/migration_failed_files.log"
        )

        # Settings
        self.backup_retention_hours = self.migration_config.get(
            "backup_retention_hours", 168
        )
        self.batch_size = self.migration_config.get("batch_size", 50)
        self.temp_prefix = self.migration_config.get(
            "temp_collection_prefix", "temp_migration_"
        )
        self.progress_update_files = self.migration_config.get(
            "progress_update_interval_files", 5
        )
        self.progress_update_seconds = self.migration_config.get(
            "progress_update_interval_seconds", 30
        )
        self.memory_cleanup_interval = self.migration_config.get(
            "memory_cleanup_interval_files", 50
        )
        self.validation_threshold = self.migration_config.get(
            "validation_similarity_threshold", 0.85
        )
        self.auto_rollback = self.migration_config.get(
            "rollback_on_validation_fail", True
        )

        # State management
        self.state_manager = MigrationStateManager(self.state_file)

        # Progress tracking (volatile)
        self._current_progress: Optional[MigrationProgress] = None
        self._migration_thread: Optional[threading.Thread] = None
        self._stop_requested = False

        # Statistics
        self._failed_files: List[str] = []
        self._start_time: Optional[float] = None

    def check_migration_needed(self) -> Tuple[bool, str, str]:
        """
        Check if migration is needed and return status.

        Returns:
            Tuple of (migration_needed, current_model, stored_model)
        """
        # Get current model from config
        current_model = self.config.get("model", {}).get("embedding_model_name", "")

        # Get current model fingerprint (placeholder - will be calculated when needed)
        current_fingerprint = self._get_model_fingerprint(current_model)

        # Check with state manager
        needed = self.state_manager.check_migration_needed(
            current_model, current_fingerprint
        )

        state = self.state_manager.load_state()
        stored_model = state.embedding_model_name

        if needed and not state.migration_needed:
            # First time detecting - set the flag and read-only mode
            self.state_manager.set_migration_needed(stored_model, current_model)
            logger.warning(
                f"Migration detected: '{stored_model}' -> '{current_model}'. "
                "System entering read-only mode until migration completes."
            )

        return needed, current_model, stored_model

    def _get_model_fingerprint(self, model_name: str) -> str:
        """
        Generate a fingerprint for the embedding model.
        This allows detection of same-name, different-files scenarios.

        For now, uses model name + version hash. Can be enhanced to
        actually hash model files if needed.
        """
        return build_model_fingerprint(self.config, model_name)

    def get_status(self) -> Dict[str, Any]:
        """
        Get current migration status for API endpoints.

        Returns:
            Dict with migration status, progress, and system state
        """
        state = self.state_manager.load_state()
        progress = self.state_manager.get_progress()

        result = {
            "migration_needed": state.migration_needed,
            "read_only_mode": state.read_only_mode,
            "current_model": state.embedding_model_name,
            "last_migration": state.last_migration_timestamp,
            "last_status": state.last_migration_status,
            "is_migrating": self.state_manager.is_locked(self.lock_file),
        }

        if progress:
            result["progress"] = progress.to_dict()

        return result

    def start_migration(self, background: bool = True) -> MigrationResult:
        """
        Start the migration process.

        Args:
            background: If True, runs in background thread. If False, blocks.

        Returns:
            MigrationResult with status
        """
        # Check if already running
        if self.state_manager.is_locked(self.lock_file):
            return MigrationResult(
                success=False,
                message="Migration already in progress. Check /migration/status for details.",
            )

        # Check if needed
        needed, current_model, stored_model = self.check_migration_needed()
        if not needed:
            return MigrationResult(
                success=True,
                message="No migration needed. Current model matches stored state.",
            )

        # Acquire lock
        if not self.state_manager.acquire_lock(self.lock_file):
            return MigrationResult(
                success=False,
                message="Could not acquire migration lock. Another process may be running.",
            )

        try:
            if background:
                # Start in background thread
                self._stop_requested = False
                self._migration_thread = threading.Thread(
                    target=self._run_migration,
                    args=(stored_model, current_model),
                    daemon=True,
                )
                self._migration_thread.start()

                return MigrationResult(
                    success=True,
                    message="Migration started in background. Monitor progress via /migration/status",
                    old_model=stored_model,
                    new_model=current_model,
                )
            else:
                # Run synchronously
                return self._run_migration(stored_model, current_model)
        except Exception as e:
            self.state_manager.release_lock(self.lock_file)
            logger.exception("Failed to start migration")
            return MigrationResult(
                success=False,
                message=f"Failed to start migration: {str(e)}",
            )

    def stop_migration(self) -> bool:
        """Request to stop an ongoing migration."""
        if self._migration_thread and self._migration_thread.is_alive():
            self._stop_requested = True
            logger.info("Stop requested for migration")
            return True
        return False

    def _run_migration(self, old_model: str, new_model: str) -> MigrationResult:
        """
        Execute the migration workflow.

        This is the main orchestration method that runs all phases.
        """
        self._start_time = time.time()
        self._failed_files = []
        backup_path = ""

        try:
            # Phase 1: Validate source files
            self._update_progress(
                MigrationStatus.CHECKING,
                "Validating source files...",
                0,
                old_model,
                new_model,
            )
            source_files = self._validate_source_files()

            if not source_files:
                raise Exception(
                    "No valid source files found. Cannot migrate without source documents."
                )

            if self._stop_requested:
                raise Exception("Migration stopped by user request")

            # Phase 2: Create backup
            self._update_progress(
                MigrationStatus.BACKING_UP,
                "Creating safety backup...",
                5,
                old_model,
                new_model,
            )
            backup_path = self._create_backup()

            if self._stop_requested:
                raise Exception("Migration stopped by user request")

            # Phase 3: Migrate (re-ingest)
            self._update_progress(
                MigrationStatus.MIGRATING,
                "Starting re-ingestion...",
                10,
                old_model,
                new_model,
                total_files=len(source_files),
            )
            self._reingest_all(source_files, new_model)

            if self._stop_requested:
                raise Exception("Migration stopped by user request")

            # Phase 4: Validate
            self._update_progress(
                MigrationStatus.VALIDATING,
                "Validating migration...",
                90,
                old_model,
                new_model,
            )
            validation_passed = self._validate_migration(old_model, new_model)

            if not validation_passed and self.auto_rollback:
                logger.error("Validation failed, initiating rollback")
                self._rollback(backup_path)
                return MigrationResult(
                    success=False,
                    message="Migration failed validation and was rolled back",
                    old_model=old_model,
                    new_model=new_model,
                    backup_location=backup_path,
                    failed_files=self._failed_files,
                    validation_passed=False,
                )

            # Phase 5: Update state
            self._finalize_migration(new_model)

            elapsed = time.time() - self._start_time

            return MigrationResult(
                success=True,
                message="Migration completed successfully!",
                documents_processed=len(source_files) - len(self._failed_files),
                time_elapsed_seconds=elapsed,
                old_model=old_model,
                new_model=new_model,
                backup_location=backup_path,
                failed_files=self._failed_files,
                validation_passed=validation_passed,
            )

        except Exception as e:
            logger.exception("Migration failed")
            self._log_failed_files()

            # Update state to failed
            self.state_manager.set_migration_failed(str(e))

            elapsed = time.time() - (self._start_time or time.time())

            return MigrationResult(
                success=False,
                message=f"Migration failed: {str(e)}",
                documents_processed=0,
                time_elapsed_seconds=elapsed,
                old_model=old_model,
                new_model=new_model,
                backup_location=backup_path,
                failed_files=self._failed_files,
                validation_passed=False,
            )

        finally:
            # Always release lock
            self.state_manager.release_lock(self.lock_file)
            self.state_manager.clear_progress()
            self._cleanup_memory()

    def _validate_source_files(self) -> List[str]:
        """
        Extract and validate all source files from the current database.

        Returns:
            List of valid source file paths

        Raises:
            Exception if critical files are missing
        """
        return validate_source_files(self.config, self.db_path)

    def _create_backup(self) -> str:
        """
        Create a safety backup of the current database.

        Returns:
            Path to backup directory
        """
        return create_backup(self.db_path)

    def _reingest_all(self, file_paths: List[str], new_model: str):
        """
        Re-ingest all source files with the new embedding model.

        Args:
            file_paths: List of source file paths
            new_model: Name of the new embedding model
        """
        reingest_all(
            config=self.config,
            temp_prefix=self.temp_prefix,
            progress_update_files=self.progress_update_files,
            progress_update_seconds=self.progress_update_seconds,
            memory_cleanup_interval=self.memory_cleanup_interval,
            failed_files=self._failed_files,
            update_progress=self._update_progress,
            cleanup_memory=self._cleanup_memory,
            should_stop=lambda: self._stop_requested,
            swap_collections=self._atomic_collection_swap,
            file_paths=file_paths,
            new_model=new_model,
        )

    def _atomic_collection_swap(self, temp_collection_name: str):
        """
        Perform atomic swap of collections.

        1. Rename old collection to backup name
        2. Rename temp collection to main name
        """
        atomic_collection_swap(self.config, self.db_path, temp_collection_name)

    def _validate_migration(self, old_model: str, new_model: str) -> bool:
        """
        Validate that migration was successful.

        Checks:
        1. Document count matches (with tolerance for failed files)
        2. Spot check queries return semantically similar results

        Returns:
            True if validation passed, False otherwise
        """
        _ = old_model, new_model
        return validate_migration(self.config, self.migration_config)

    def _finalize_migration(self, new_model: str):
        """
        Finalize migration by updating state and cleaning up.

        Args:
            new_model: The new embedding model name
        """
        logger.info("Phase 5/5: Finalizing migration...")

        # Update state with new model info
        new_fingerprint = self._get_model_fingerprint(new_model)

        state = self.state_manager.load_state()
        state.embedding_model_name = new_model
        state.embedding_model_fingerprint = new_fingerprint

        self.state_manager.save_state(state)
        self.state_manager.clear_migration_needed()

        logger.info("Migration finalized successfully")

    def rollback_migration(self) -> MigrationResult:
        """
        Rollback to pre-migration state.

        Returns:
            MigrationResult with rollback status
        """
        logger.warning("Initiating migration rollback...")

        backup_dir = Path("data/backups")
        if not backup_dir.exists():
            return MigrationResult(
                success=False,
                message="No backup directory found. Cannot rollback.",
            )

        backup_path = find_latest_backup()
        if backup_path is None:
            return MigrationResult(
                success=False,
                message="No migration backups found. Cannot rollback.",
            )

        try:
            self._rollback(str(backup_path))

            return MigrationResult(
                success=True,
                message=f"Rollback completed successfully using backup: {backup_path}",
                backup_location=str(backup_path),
            )

        except Exception as e:
            logger.exception("Rollback failed")
            return MigrationResult(
                success=False,
                message=f"Rollback failed: {str(e)}",
            )

    def _rollback(self, backup_path: str):
        """
        Execute rollback to backup.

        Args:
            backup_path: Path to backup directory
        """
        self._stop_requested = True
        rollback_to_backup(backup_path, self.db_path, self.state_manager)

    def _update_progress(
        self,
        status: MigrationStatus,
        message: str,
        progress_percent: float,
        old_model: str = "",
        new_model: str = "",
        files_processed: int = 0,
        total_files: int = 0,
        current_file: str = "",
    ):
        """Update migration progress tracking."""
        progress = MigrationProgress(
            status=status,
            current_file=current_file or message,
            files_processed=files_processed,
            total_files=total_files,
            progress_percent=progress_percent,
            start_time=datetime.fromtimestamp(self._start_time).isoformat()
            if self._start_time
            else None,
            current_model=old_model,
            target_model=new_model,
            failed_files=self._failed_files,
        )

        # Calculate ETA
        if self._start_time and files_processed > 0 and total_files > 0:
            elapsed = time.time() - self._start_time
            rate = files_processed / elapsed
            remaining = total_files - files_processed
            eta = int(remaining / rate) if rate > 0 else 0
            progress.eta_seconds = eta

        self.state_manager.update_progress(progress)
        logger.info(f"Migration progress: {progress_percent:.1f}% - {message}")

    def _log_failed_files(self):
        """Log failed files to dedicated log file."""
        log_failed_files(self._failed_files, self.failed_files_log)

    def _cleanup_memory(self):
        """Clean up memory during long-running operations."""
        cleanup_memory(TORCH_AVAILABLE, torch)

    def cleanup_old_backups(self) -> int:
        """
        Remove migration backups older than retention period.

        Returns:
            Number of backups removed
        """
        return cleanup_old_backups(self.backup_retention_hours)


# Convenience function for direct usage
def check_and_alert_migration(
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Check if migration is needed and return alert information.
    Use this in startup routines.

    Returns:
        Dict with migration status and alert details
    """
    manager = MigrationManager(config)
    needed, current_model, stored_model = manager.check_migration_needed()

    return {
        "migration_needed": needed,
        "current_model": current_model,
        "stored_model": stored_model,
        "read_only_mode": manager.state_manager.load_state().read_only_mode,
        "alert": needed,
        "message": (
            f"Migration required: '{stored_model}' -> '{current_model}'. "
            "Call POST /migration/start to begin upgrade."
        )
        if needed
        else "System is up to date.",
    }
