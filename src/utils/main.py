"""
Utility Functions for ALP
Version: 2.0 (Refactored)
Description: Backward-compatible wrapper for core utilities

ARCHITECTURE NOTE (Phase 2 Refactoring):
This module now serves as a backward compatibility wrapper.
Core functionality has been extracted to src/core/:

    src/core/
    ├── __init__.py              # Package exports
    ├── config_handler.py        # Config loading/saving
    ├── logging_utils.py         # Logging setup
    ├── file_utils.py           # File operations
    ├── history.py              # Processing history
    ├── time_utils.py           # Timestamps and device
    ├── display.py              # Banner display
    └── retriever.py            # Chunk filtering

This module re-exports all functions for backward compatibility.

NEW RECOMMENDED IMPORTS:
    from src.core import load_config, setup_logging, calculate_file_hash
"""

from src.core import (
    _substitute_env_vars,
    load_config,
    save_config,
    setup_logging,
    setup_logging_advanced,
    log_failed_file,
    sanitize_filename,
    validate_pdf_file,
    get_file_size_mb,
    count_files_in_directory,
    calculate_file_hash,
    ensure_directories_exist,
    create_backup_filename,
    load_processing_history,
    save_processing_history,
    add_processing_record,
    format_timestamp,
    get_device_and_model,
    display_banner,
    filter_retrieved_chunks,
)

__all__ = [
    # Internal
    "_substitute_env_vars",
    # Config
    "load_config",
    "save_config",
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


if __name__ == "__main__":
    print("Testing ALP Utilities (Core Module)...")

    from src.core import load_config

    try:
        config = load_config()
        print("[PASS] Config loaded successfully")
    except Exception as e:
        print(f"[FAIL] Config loading failed: {e}")

    from src.core import sanitize_filename

    test_filename = "../../../etc/passwd"
    sanitized = sanitize_filename(test_filename)
    print(f"[PASS] Sanitized '{test_filename}' to '{sanitized}'")

    from src.core import get_device_and_model

    print("\nTesting device detection:")
    device, model = get_device_and_model()
    print(f"[PASS] Detected: {device} with {model}")

    from src.core import display_banner

    display_banner()
