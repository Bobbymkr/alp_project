"""
Utils Package for ALP
Contains utility functions and modules
"""

from .main import (
    _substitute_env_vars,
    load_config,
    save_config,
    setup_logging,
    setup_logging_advanced,
    ensure_directories_exist,
    sanitize_filename,
    log_failed_file,
    get_file_size_mb,
    format_timestamp,
    validate_pdf_file,
    count_files_in_directory,
    create_backup_filename,
    display_banner,
    calculate_file_hash,
    load_processing_history,
    save_processing_history,
    add_processing_record,
    get_device_and_model,
    filter_retrieved_chunks,
)

from .rotation import (
    rotate_pilot_logs,
    check_rotation_needed,
    get_archive_count,
    manual_rotate_logs,
    get_log_size_mb,
)

__all__ = [
    # Main utilities
    "_substitute_env_vars",
    "load_config",
    "save_config",
    "setup_logging",
    "setup_logging_advanced",
    "ensure_directories_exist",
    "sanitize_filename",
    "log_failed_file",
    "get_file_size_mb",
    "format_timestamp",
    "validate_pdf_file",
    "count_files_in_directory",
    "create_backup_filename",
    "display_banner",
    "calculate_file_hash",
    "load_processing_history",
    "save_processing_history",
    "add_processing_record",
    "get_device_and_model",
    "filter_retrieved_chunks",
    # Rotation utilities
    "rotate_pilot_logs",
    "check_rotation_needed",
    "get_archive_count",
    "manual_rotate_logs",
    "get_log_size_mb",
]
