"""
Logging Utilities Module for ALP

Provides logging setup and configuration with file and console handlers.
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional


def setup_logging_advanced(config: Dict[str, Any]) -> logging.Logger:
    """
    Set up the logging system based on configuration.

    Args:
        config: Configuration dictionary

    Returns:
        Configured logger instance
    """
    log_config = config.get("logging", {})
    log_file = log_config.get("log_file", "logs/alp.log")
    log_level = log_config.get("log_level", "INFO")
    log_format = log_config.get(
        "log_format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    logger = logging.getLogger("ALP")
    logger.info("Logging system initialized")
    return logger


def setup_logging(config_or_path: Any) -> logging.Logger:
    """
    Backwards-compatible logging setup.

    Supports both config dict and simple log file path.

    Args:
        config_or_path: Either a configuration dict or a log file path

    Returns:
        Configured logger instance
    """
    if isinstance(config_or_path, dict):
        return setup_logging_advanced(config_or_path)

    log_file_path = config_or_path

    log_dir = os.path.dirname(log_file_path)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_file_path, encoding="utf-8")],
    )

    logger = logging.getLogger("ALP")
    logger.info("Logging system initialized (basic)")
    return logger


def log_failed_file(filepath: str, error_message: str, config: Dict[str, Any]) -> None:
    """
    Record when a file fails to process.

    Implements fail-soft policy: log and continue.

    Args:
        filepath: Path to the file that failed
        error_message: Description of what went wrong
        config: Configuration dictionary
    """
    logger = logging.getLogger("ALP")
    logger.error(f"Failed to process file: {filepath} - Error: {error_message}")

    failed_log = config.get("logging", {}).get(
        "failed_processing_log", "logs/failed_processing.txt"
    )

    log_dir = os.path.dirname(failed_log)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(failed_log, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {filepath} - {error_message}\n")
