"""
Processing History Module for ALP

Provides processing history tracking with atomic JSON writes.
"""

import datetime
import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from .file_utils import calculate_file_hash, get_file_size_mb
from .time_utils import format_timestamp


def load_processing_history() -> Dict[str, Any]:
    """
    Load processing history from JSON file.

    Returns an empty structure if the file doesn't exist yet.

    Returns:
        History dictionary with processed_files and statistics
    """
    history_file = "logs/ingestion_history.json"

    if not os.path.exists(history_file):
        return {
            "version": "1.0",
            "last_updated": format_timestamp(),
            "processed_files": [],
            "statistics": {
                "total_files_processed": 0,
                "successful": 0,
                "failed": 0,
                "total_chunks_created": 0,
                "total_processing_time_seconds": 0.0,
            },
        }

    try:
        with open(history_file, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        logging.getLogger("ALP").warning(
            f"Error loading processing history: {e}. Starting fresh."
        )
        return {
            "version": "1.0",
            "last_updated": format_timestamp(),
            "processed_files": [],
            "statistics": {
                "total_files_processed": 0,
                "successful": 0,
                "failed": 0,
                "total_chunks_created": 0,
                "total_processing_time_seconds": 0.0,
            },
        }


def save_processing_history(history: Dict[str, Any]) -> None:
    """
    Save processing history to JSON file.

    Performs atomic writes to prevent corruption.

    Args:
        history: History dictionary to save

    Raises:
        OSError: If file cannot be written
    """
    history_file = "logs/ingestion_history.json"

    log_dir = os.path.dirname(history_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    history["last_updated"] = format_timestamp()

    temp_file = history_file + ".tmp"
    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

        if os.path.exists(history_file):
            os.replace(temp_file, history_file)
        else:
            os.rename(temp_file, history_file)
    except OSError as e:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except OSError:
                pass
        raise OSError(f"Cannot save processing history: {e}") from e


def add_processing_record(
    file_path: str,
    status: str,
    config: Dict[str, Any],
    **kwargs: Any,
) -> None:
    """
    Add a processing record to history.

    Updates processing history with a new record and statistics.

    Args:
        file_path: Path to processed file
        status: 'success' or 'failed'
        config: Configuration dictionary
        **kwargs: Additional fields (chunks_created, error_message, etc.)
    """
    history = load_processing_history()

    record: Dict[str, Any] = {
        "file_path": file_path,
        "file_name": os.path.basename(file_path),
        "processed_at": format_timestamp(),
        "status": status,
        **kwargs,
    }

    if "file_hash" not in record:
        try:
            record["file_hash"] = calculate_file_hash(file_path)
        except Exception:
            record["file_hash"] = None

    if "file_size_mb" not in record:
        record["file_size_mb"] = get_file_size_mb(file_path)

    history["processed_files"].append(record)

    stats = history["statistics"]
    stats["total_files_processed"] += 1

    if status == "success":
        stats["successful"] += 1
        stats["total_chunks_created"] += kwargs.get("chunks_created", 0)
    else:
        stats["failed"] += 1

    stats["total_processing_time_seconds"] += kwargs.get("processing_time_seconds", 0.0)

    save_processing_history(history)
