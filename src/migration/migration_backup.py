"""
Backup and rollback helpers for the Phoenix migration system.
"""

import logging
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from src.migration.migration_state import MigrationStateManager
from src.utils import format_timestamp

logger = logging.getLogger(__name__)


def create_backup(db_path: str, backup_root: str = "data/backups") -> str:
    """
    Create a safety backup of the current database.

    Returns:
        Path to the backup directory
    """
    logger.info("Phase 2/5: Creating safety backup...")

    timestamp = format_timestamp().replace(":", "-").replace(" ", "_")
    backup_dir = Path(backup_root)
    backup_dir.mkdir(parents=True, exist_ok=True)

    backup_path = backup_dir / f"migration_backup_{timestamp}"

    try:
        if Path(db_path).exists():
            shutil.copytree(db_path, backup_path, dirs_exist_ok=True)
            logger.info(f"Backup created at: {backup_path}")
        else:
            logger.warning(f"Database path does not exist: {db_path}")

        return str(backup_path)

    except Exception as exc:
        logger.exception("Failed to create backup")
        raise Exception(f"Failed to create backup: {str(exc)}")


def find_latest_backup(backup_root: str = "data/backups") -> Optional[Path]:
    """Find the most recent migration backup, if one exists."""
    backup_dir = Path(backup_root)
    if not backup_dir.exists():
        return None

    migration_backups = sorted(
        [entry for entry in backup_dir.iterdir() if entry.name.startswith("migration_backup_")],
        key=lambda entry: entry.stat().st_mtime,
        reverse=True,
    )

    return migration_backups[0] if migration_backups else None


def rollback_to_backup(
    backup_path: str,
    db_path: str,
    state_manager: MigrationStateManager,
) -> None:
    """
    Restore the database from a backup and update migration state.
    """
    logger.info(f"Rolling back to backup: {backup_path}")

    if not Path(backup_path).exists():
        raise Exception(f"Backup not found: {backup_path}")

    if Path(db_path).exists():
        shutil.rmtree(db_path)
        logger.info("Removed current database")

    shutil.copytree(backup_path, db_path)
    logger.info("Restored database from backup")

    state = state_manager.load_state()
    state.last_migration_status = "rolled_back"
    state.read_only_mode = False
    state.migration_needed = True
    state_manager.save_state(state)

    logger.info("Rollback completed")


def log_failed_files(failed_files: List[str], failed_files_log: str) -> None:
    """Write failed file paths to the dedicated migration log."""
    if not failed_files:
        return

    try:
        log_path = Path(failed_files_log)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        timestamp = format_timestamp()
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(f"\n{'=' * 60}\n")
            handle.write(f"Migration Failed Files - {timestamp}\n")
            handle.write(f"{'=' * 60}\n")
            for file_path in failed_files:
                handle.write(f"{file_path}\n")

        logger.info(f"Logged {len(failed_files)} failed files to {log_path}")

    except Exception as exc:
        logger.error(f"Failed to write failed files log: {exc}")


def cleanup_old_backups(
    backup_retention_hours: int,
    backup_root: str = "data/backups",
) -> int:
    """
    Remove migration backups older than the retention period.

    Returns:
        Number of backups removed
    """
    backup_dir = Path(backup_root)
    if not backup_dir.exists():
        return 0

    cutoff_time = datetime.now() - timedelta(hours=backup_retention_hours)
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
            except Exception as exc:
                logger.error(f"Failed to remove backup {backup}: {exc}")

    return removed_count
