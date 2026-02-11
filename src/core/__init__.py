"""
Core Utilities Package for ALP

Modular utilities organized by responsibility:
- config_handler: Configuration loading and saving
- secure_config: Secure configuration with secret detection
- logging_utils: Logging setup and utilities
- file_utils: File operations and validation
- history: Processing history tracking
- time_utils: Timestamp and device utilities
- display: Banner and display functions
- retriever: Chunk filtering and retrieval utilities
"""

from .config_handler import _substitute_env_vars, load_config, save_config
from .secure_config import load_secure_config, load_config as secure_load_config
from .logging_utils import setup_logging, setup_logging_advanced, log_failed_file
from .file_utils import (
    sanitize_filename,
    validate_pdf_file,
    get_file_size_mb,
    count_files_in_directory,
    calculate_file_hash,
    ensure_directories_exist,
    create_backup_filename,
)
from .history import (
    load_processing_history,
    save_processing_history,
    add_processing_record,
)
from .time_utils import format_timestamp, get_device_and_model
from .display import display_banner
from .retriever import filter_retrieved_chunks

__all__ = [
    # Config
    "load_config",
    "save_config",
    # Secure Config
    "load_secure_config",
    # Logging
    "setup_logging",
    "setup_logging_advanced",
    "log_failed_file",
    # File Utils
    "sanitize_filename",
    "validate_pdf_file",
    "get_file_size_mb",
    "count_files_in_directory",
    "calculate_file_hash",
    "ensure_directories_exist",
    "create_backup_filename",
    # History
    "load_processing_history",
    "save_processing_history",
    "add_processing_record",
    # Time/Device
    "format_timestamp",
    "get_device_and_model",
    # Display
    "display_banner",
    # Retriever
    "filter_retrieved_chunks",
]
