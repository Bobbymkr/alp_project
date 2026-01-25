"""
Log Rotation Utilities for ALP
Version: 1.0
Description: Handles log file rotation to prevent performance degradation
"""

import os
import zipfile
from datetime import datetime
from typing import Optional

import yaml


def rotate_pilot_logs() -> Optional[str]:
    """
    Rotates the current auto-pilot log to archive and starts a fresh log.

    This function:
    1. Loads configuration from config.yaml
    2. Creates archive directory if it doesn't exist
    3. Creates timestamped ZIP archive of current log
    4. Starts fresh log file with session header

    Returns:
        Path to the new (fresh) log file, or None if rotation failed
    """
    try:
        # Load configuration
        with open("config.yaml", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        logs_config = config.get("logs", {})
        pilot_path = logs_config.get("pilot_file", "logs/auto_pilot_v1.log")
        archive_folder = logs_config.get("archive_folder", "logs/archive")

        # Create archive folder if missing
        if not os.path.exists(archive_folder):
            os.makedirs(archive_folder, exist_ok=True)

        # Create timestamp for archive name
        date_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        # Create archive name
        archive_name = f"auto_pilot_archive_{date_str}.zip"
        archive_path = os.path.join(archive_folder, archive_name)

        # Create ZIP archive (only if pilot log exists)
        if os.path.exists(pilot_path):
            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zip_ref:
                zip_ref.write(pilot_path, os.path.basename(pilot_path))

        # Create fresh log file
        with open(pilot_path, "w", encoding="utf-8") as f:
            f.write("=== NEW SESSION ===\n")
            f.write(f"Started: {datetime.now().isoformat()}\n")
            f.write("=" * 50 + "\n")

        return pilot_path  # pilot_path is guaranteed to exist here

    except Exception as e:
        print(f"Error during log rotation: {str(e)}")
        return None


def get_log_size_mb(log_path: str) -> float:
    """
    Get the size of a log file in MB.

    Args:
        log_path: Path to the log file

    Returns:
        Size in MB, or 0.0 if file doesn't exist
    """
    try:
        if os.path.exists(log_path):
            size_bytes = os.path.getsize(log_path)
            return size_bytes / (1024 * 1024)
        return 0.0
    except Exception:
        return 0.0


def check_rotation_needed(log_path: str, max_size_mb: float = 500) -> bool:
    """
    Check if log rotation is needed based on file size.

    Args:
        log_path: Path to the log file
        max_size_mb: Maximum size in MB before rotation

    Returns:
        True if rotation is needed, False otherwise
    """
    current_size_mb = get_log_size_mb(log_path)
    return current_size_mb >= max_size_mb


def get_archive_count(archive_folder: str) -> int:
    """
    Count the number of archive files in the archive folder.

    Args:
        archive_folder: Path to the archive folder

    Returns:
        Number of ZIP files in the archive folder
    """
    try:
        if not os.path.exists(archive_folder):
            return 0

        files = [f for f in os.listdir(archive_folder) if f.endswith(".zip")]
        return len(files)
    except Exception:
        return 0


def manual_rotate_logs() -> bool:
    """
    Manually trigger log rotation for testing purposes.

    Returns:
        True if rotation successful, False otherwise
    """
    print("Manually triggering log rotation...")
    result = rotate_pilot_logs()
    if result:
        print(f"Log rotation completed. New log file: {result}")
        return True
    else:
        print("Log rotation failed.")
        return False
