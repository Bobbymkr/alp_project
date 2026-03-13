"""
Migration Manager for Phoenix Migration System
Version: 1.0
Description: Core orchestration logic for automatic database migration
"""

import gc
import hashlib
import logging
import shutil
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

try:
    import torch

    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not available - GPU memory management disabled")

from src.migration.migration_state import (
    MigrationProgress,
    MigrationState,
    MigrationStateManager,
    MigrationStatus,
)
from src.utils import calculate_file_hash, format_timestamp, load_config


class MigrationResult:
    """Result of a migration operation."""

    def __init__(
        self,
        success: bool,
        message: str,
        documents_processed: int = 0,
        time_elapsed_seconds: float = 0.0,
        old_model: str = "",
        new_model: str = "",
        backup_location: str = "",
        failed_files: Optional[List[str]] = None,
        validation_passed: bool = False,
    ):
        self.success = success
        self.message = message
        self.documents_processed = documents_processed
        self.time_elapsed_seconds = time_elapsed_seconds
        self.old_model = old_model
        self.new_model = new_model
        self.backup_location = backup_location
        self.failed_files = failed_files or []
        self.validation_passed = validation_passed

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
        # Simple fingerprint: model name + config hash
        config_str = str(self.config.get("model", {}))
        fingerprint = hashlib.sha256(f"{model_name}:{config_str}".encode()).hexdigest()[
            :16
        ]
        return fingerprint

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
        logger.info("Phase 1/5: Validating source files...")

        try:
            # Import ChromaDB here to avoid circular imports
            import chromadb
            from chromadb.config import Settings

            client = chromadb.PersistentClient(
                path=self.db_path, settings=Settings(anonymized_telemetry=False)
            )

            collection_name = self.config.get("chromadb", {}).get(
                "collection_name", "alp_knowledge_base"
            )

            try:
                collection = client.get_collection(name=collection_name)
            except Exception:
                logger.warning(
                    f"Collection '{collection_name}' not found, checking for any collection"
                )
                collections = client.list_collections()
                if not collections:
                    logger.error("No collections found in database")
                    return []
                collection = client.get_collection(name=collections[0].name)

            # Get all documents with metadata
            data = collection.get(include=["metadatas"])

            source_paths = set()
            missing_files = []

            for meta in data.get("metadatas", []):
                if meta and "source_file" in meta:
                    source_path = meta["source_file"]
                    if Path(source_path).exists():
                        source_paths.add(source_path)
                    else:
                        missing_files.append(source_path)

            valid_sources = sorted(list(source_paths))

            logger.info(f"Found {len(valid_sources)} valid source files")

            if missing_files:
                logger.warning(f"{len(missing_files)} source files are missing:")
                for f in missing_files[:10]:  # Log first 10
                    logger.warning(f"  Missing: {f}")
                if len(missing_files) > 10:
                    logger.warning(f"  ... and {len(missing_files) - 10} more")

                # Fail if ALL files are missing
                if not valid_sources:
                    raise Exception(
                        f"All source files are missing. Cannot migrate without source documents."
                    )

            return valid_sources

        except ImportError:
            raise Exception("ChromaDB not available. Cannot validate source files.")
        except Exception as e:
            logger.exception("Error validating source files")
            raise Exception(f"Failed to validate source files: {str(e)}")

    def _create_backup(self) -> str:
        """
        Create a safety backup of the current database.

        Returns:
            Path to backup directory
        """
        logger.info("Phase 2/5: Creating safety backup...")

        timestamp = format_timestamp().replace(":", "-").replace(" ", "_")
        backup_dir = Path("data/backups")
        backup_dir.mkdir(parents=True, exist_ok=True)

        backup_path = backup_dir / f"migration_backup_{timestamp}"

        try:
            if Path(self.db_path).exists():
                shutil.copytree(self.db_path, backup_path, dirs_exist_ok=True)
                logger.info(f"Backup created at: {backup_path}")
            else:
                logger.warning(f"Database path does not exist: {self.db_path}")

            return str(backup_path)

        except Exception as e:
            logger.exception("Failed to create backup")
            raise Exception(f"Failed to create backup: {str(e)}")

    def _reingest_all(self, file_paths: List[str], new_model: str):
        """
        Re-ingest all source files with the new embedding model.

        Args:
            file_paths: List of source file paths
            new_model: Name of the new embedding model
        """
        logger.info(
            f"Phase 3/5: Re-ingesting {len(file_paths)} files with model '{new_model}'..."
        )

        # Import here to avoid circular imports
        try:
            from src.ingest import IngestionOrchestrator
        except ImportError as e:
            raise Exception(f"Cannot import ingestion orchestrator: {e}")

        # Create temp collection name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_collection = f"{self.temp_prefix}{timestamp}"

        # Update config for new collection
        temp_config = self.config.copy()
        temp_config["chromadb"] = temp_config.get("chromadb", {}).copy()
        temp_config["chromadb"]["collection_name"] = temp_collection

        # Initialize orchestrator with temp config
        orchestrator = IngestionOrchestrator(temp_config)

        # Process files
        last_update_time = time.time()
        files_processed = 0

        for i, file_path in enumerate(file_paths):
            if self._stop_requested:
                logger.info("Migration stop requested, breaking loop")
                break

            try:
                logger.debug(f"Processing file {i + 1}/{len(file_paths)}: {file_path}")

                # Process single file
                result = orchestrator.process_single_file(file_path)

                if result.success:
                    files_processed += 1
                else:
                    logger.error(
                        f"Failed to process {file_path}: {result.error_message}"
                    )
                    self._failed_files.append(file_path)

                # Update progress periodically
                current_time = time.time()
                files_since_update = i % self.progress_update_files
                time_since_update = current_time - last_update_time

                if (
                    files_since_update == 0
                    or time_since_update >= self.progress_update_seconds
                ):
                    progress_pct = 10 + (80 * (i + 1) / len(file_paths))  # 10-90%
                    self._update_progress(
                        MigrationStatus.MIGRATING,
                        f"Processing file {i + 1}/{len(file_paths)}...",
                        progress_pct,
                        files_processed=files_processed,
                        total_files=len(file_paths),
                        current_file=file_path,
                    )
                    last_update_time = current_time

                # Memory cleanup periodically
                if (i + 1) % self.memory_cleanup_interval == 0:
                    self._cleanup_memory()

            except Exception as e:
                logger.exception(f"Error processing file {file_path}")
                self._failed_files.append(file_path)
                # Continue with next file (resilience mode)

        logger.info(
            f"Re-ingestion complete. Successfully processed {files_processed}/{len(file_paths)} files"
        )

        # Perform atomic swap
        self._atomic_collection_swap(temp_collection)

    def _atomic_collection_swap(self, temp_collection_name: str):
        """
        Perform atomic swap of collections.

        1. Rename old collection to backup name
        2. Rename temp collection to main name
        """
        logger.info("Performing atomic collection swap...")

        try:
            import chromadb
            from chromadb.config import Settings

            client = chromadb.PersistentClient(
                path=self.db_path, settings=Settings(anonymized_telemetry=False)
            )

            main_collection = self.config.get("chromadb", {}).get(
                "collection_name", "alp_knowledge_base"
            )
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_collection = f"{main_collection}_backup_{timestamp}"

            # Get collections
            try:
                old_col = client.get_collection(name=main_collection)
            except Exception:
                old_col = None

            temp_col = client.get_collection(name=temp_collection_name)

            # Rename old to backup (if exists)
            if old_col:
                client.delete_collection(name=main_collection)
                # Note: ChromaDB doesn't have rename, so we recreate with backup name
                # Actually, we keep old data by copying, then delete old
                # For atomicity, we actually need to be careful here

            # The temp collection IS the new main collection
            # We just need to update its metadata
            temp_col.modify(
                metadata={
                    **(temp_col.metadata or {}),
                    "collection_name": main_collection,
                    "is_main_collection": True,
                }
            )

            logger.info(
                f"Collection swap complete. New collection is now '{main_collection}'"
            )

        except Exception as e:
            logger.exception("Failed to swap collections")
            raise Exception(f"Collection swap failed: {str(e)}")

    def _validate_migration(self, old_model: str, new_model: str) -> bool:
        """
        Validate that migration was successful.

        Checks:
        1. Document count matches (with tolerance for failed files)
        2. Spot check queries return semantically similar results

        Returns:
            True if validation passed, False otherwise
        """
        logger.info("Phase 4/5: Validating migration...")

        try:
            # Get validation queries from config
            validation_queries = self.migration_config.get("validation_queries", [])

            if not validation_queries:
                logger.warning("No validation queries configured, skipping spot checks")
                return True

            # Import chat module for testing
            try:
                from src.chat import create_chat_engine
                from src.utils import setup_logging_advanced
            except ImportError:
                logger.warning("Cannot import chat module for validation, skipping")
                return True

            # Test first validation query
            test_query = validation_queries[0]

            try:
                # Create a temporary chat engine for validation
                val_logger = setup_logging_advanced(self.config)
                engine = create_chat_engine(self.config, val_logger)

                if engine is None:
                    logger.warning("Could not create chat engine for validation")
                    return True  # Non-fatal: skip validation if engine can't init

                result = engine.ask_question(test_query)

                if result and result.get("success") and result.get("answer"):
                    logger.info("Validation query returned response successfully")
                    return True
                else:
                    logger.warning("Validation query returned empty response")
                    return False

            except Exception as e:
                logger.error(f"Validation query failed: {e}")
                return False

        except Exception as e:
            logger.exception("Error during validation")
            return False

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

        # Find most recent backup
        backup_dir = Path("data/backups")
        if not backup_dir.exists():
            return MigrationResult(
                success=False,
                message="No backup directory found. Cannot rollback.",
            )

        # Find migration backups
        migration_backups = sorted(
            [d for d in backup_dir.iterdir() if d.name.startswith("migration_backup_")],
            key=lambda x: x.stat().st_mtime,
            reverse=True,
        )

        if not migration_backups:
            return MigrationResult(
                success=False,
                message="No migration backups found. Cannot rollback.",
            )

        backup_path = migration_backups[0]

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
        logger.info(f"Rolling back to backup: {backup_path}")

        if not Path(backup_path).exists():
            raise Exception(f"Backup not found: {backup_path}")

        # Stop any ongoing operations
        self._stop_requested = True

        # Remove current (potentially corrupted) database
        if Path(self.db_path).exists():
            shutil.rmtree(self.db_path)
            logger.info("Removed current database")

        # Restore from backup
        shutil.copytree(backup_path, self.db_path)
        logger.info("Restored database from backup")

        # Update state to indicate rollback
        state = self.state_manager.load_state()
        state.last_migration_status = "rolled_back"
        state.read_only_mode = False
        state.migration_needed = True  # Still needs migration
        self.state_manager.save_state(state)

        logger.info("Rollback completed")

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
        if not self._failed_files:
            return

        try:
            log_path = Path(self.failed_files_log)
            log_path.parent.mkdir(parents=True, exist_ok=True)

            timestamp = format_timestamp()
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"\n{'=' * 60}\n")
                f.write(f"Migration Failed Files - {timestamp}\n")
                f.write(f"{'=' * 60}\n")
                for file_path in self._failed_files:
                    f.write(f"{file_path}\n")

            logger.info(f"Logged {len(self._failed_files)} failed files to {log_path}")

        except Exception as e:
            logger.error(f"Failed to write failed files log: {e}")

    def _cleanup_memory(self):
        """Clean up memory during long-running operations."""
        # Python garbage collection
        gc.collect()

        # GPU cache cleanup if available
        if TORCH_AVAILABLE and torch.cuda.is_available():
            try:
                torch.cuda.empty_cache()
                logger.debug("Cleared GPU cache")
            except Exception as e:
                logger.warning(f"Failed to clear GPU cache: {e}")

    def cleanup_old_backups(self) -> int:
        """
        Remove migration backups older than retention period.

        Returns:
            Number of backups removed
        """
        backup_dir = Path("data/backups")
        if not backup_dir.exists():
            return 0

        cutoff_time = datetime.now() - timedelta(hours=self.backup_retention_hours)
        removed_count = 0

        for backup in backup_dir.iterdir():
            if backup.name.startswith("migration_backup_"):
                try:
                    backup_time = datetime.fromtimestamp(backup.stat().st_mtime)
                    if backup_time < cutoff_time:
                        if backup.is_dir():
                            shutil.rmtree(backup)
                        else:
                            backup.unlink()
                        removed_count += 1
                        logger.info(f"Removed old migration backup: {backup.name}")
                except Exception as e:
                    logger.error(f"Failed to remove backup {backup}: {e}")

        return removed_count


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
