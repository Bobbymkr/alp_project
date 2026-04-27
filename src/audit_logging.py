"""
Logging helpers for the audit workflow.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Any, Dict

import yaml

from src.utils import (
    check_rotation_needed,
    format_timestamp,
    rotate_pilot_logs,
)


def log_audit_report(
    result: Dict[str, Any],
    file_hash: str,
    config: Dict[str, Any],
    logger: logging.Logger,
) -> None:
    """Append a single audit result row to the audit report file."""
    report_file = "logs/audit_report.txt"
    log_dir = os.path.dirname(report_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    try:
        source_file = result.get("source_file", "Unknown")
        document_name = os.path.basename(source_file) if source_file else "Unknown"
        date_str = format_timestamp()
        score = result.get("score", 0)
        total_questions = result.get("total_questions", 3)
        status = result.get("status", "ERROR")
        report_line = (
            f"{document_name},{date_str},{file_hash[:16]}...,{score},"
            f"{total_questions},{status},{source_file}\n"
        )
        file_exists = os.path.exists(report_file)

        with open(report_file, "a", encoding="utf-8") as f:
            if not file_exists:
                header = (
                    "Document Name,Date,File Hash,Score,Total Questions,Status,Source File\n"
                )
                f.write(header)
            f.write(report_line)

        logger.info(f"Audit report logged to {report_file}")
    except Exception as e:
        logger.warning(f"Error logging audit report: {str(e)}")


def write_log(message: str, level: str = "info") -> None:
    """Write a log entry to the auto-pilot log with size-based rotation."""
    try:
        with open("config.yaml", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        logs_config = config.get("logs", {})
        pilot_file = logs_config.get("pilot_file", "logs/auto_pilot_v1.log")
        max_size_mb = logs_config.get("max_file_size_mb", 500)

        if check_rotation_needed(pilot_file, max_size_mb):
            logging.getLogger("ALP").info(
                "[AUTO-PILOT] Log size limit reached, triggering rotation..."
            )
            rotate_pilot_logs()

        log_dir = os.path.dirname(pilot_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        level_upper = level.upper()
        log_entry = f"{timestamp} | {level_upper} | {message}\n"

        with open(pilot_file, "a", encoding="utf-8") as f:
            f.write(log_entry)

    except Exception as e:
        logging.getLogger("ALP").warning(f"Failed to write to pilot log: {str(e)}")
