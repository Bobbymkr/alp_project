"""
File Utilities Module for ALP

Provides file operations, validation, and helper functions.
"""

import datetime
import hashlib
import os
from datetime import datetime
from typing import Any, Dict, List
from typing import Dict, List


def sanitize_filename(filename: str) -> str:
    """
    Clean a filename to make it safe for file operations.

    Removes dangerous characters that could be used for security attacks.
    Prevents path traversal attacks.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename safe for file operations
    """
    filename = os.path.basename(filename)

    dangerous_chars = ["..", "/", "\\", "\0"]
    for char in dangerous_chars:
        filename = filename.replace(char, "_")

    return filename


def validate_pdf_file(filepath: str) -> bool:
    """
    Check if a file is a valid PDF that can be processed.

    Performs comprehensive security checks:
    1. File exists
    2. File is actually a file (not a folder)
    3. File has .pdf extension
    4. File is not empty
    5. Magic number verification (%PDF header)
    6. File size limits (max 100MB)

    Args:
        filepath: Path to the file to check

    Returns:
        True if file is valid PDF, False otherwise
    """
    if not os.path.exists(filepath):
        return False

    if not os.path.isfile(filepath):
        return False

    if not filepath.lower().endswith(".pdf"):
        return False

    if os.path.getsize(filepath) == 0:
        return False

    max_size_mb = 100
    file_size_mb = os.path.getsize(filepath) / (1024 * 1024)
    if file_size_mb > max_size_mb:
        return False

    try:
        with open(filepath, "rb") as f:
            header = f.read(4)
            if header != b"%PDF":
                return False
    except (OSError, PermissionError):
        return False

    return True


def get_file_size_mb(filepath: str) -> float:
    """
    Calculate file size in megabytes.

    Args:
        filepath: Path to the file

    Returns:
        File size in MB (rounded to 2 decimal places), 0.0 if error
    """
    try:
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        return round(size_mb, 2)
    except OSError:
        return 0.0


def count_files_in_directory(directory: str, extension: str = ".pdf") -> int:
    """
    Count how many files of a certain type are in a folder.

    Args:
        directory: Directory path to search
        extension: File extension to count

    Returns:
        Number of matching files, 0 if directory doesn't exist
    """
    if not os.path.exists(directory):
        return 0

    count = 0
    for filename in os.listdir(directory):
        if filename.lower().endswith(extension.lower()):
            count += 1

    return count


def calculate_file_hash(filepath: str) -> str:
    """
    Calculate SHA256 hash of file for deduplication.

    Reads file in chunks to handle large files efficiently.

    Args:
        filepath: Path to the file

    Returns:
        SHA256 hash as hexadecimal string

    Raises:
        FileNotFoundError: If file doesn't exist
        OSError: If file cannot be read
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    sha256_hash = hashlib.sha256()

    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
    except OSError as e:
        raise OSError(f"Cannot read file {filepath}: {e}") from e

    return sha256_hash.hexdigest()


def ensure_directories_exist(config: Dict[str, Any]) -> None:
    """
    Create all necessary folders if they don't exist.

    Checks configuration and creates folders for:
    - Data storage, new books, database, backups, logs, test documents.

    Args:
        config: Configuration dictionary containing paths
    """
    paths = config.get("paths", {})

    directories = [
        paths.get("data_dir", "data"),
        paths.get("new_books_dir", "data/new_books"),
        paths.get("chroma_db_dir", "data/chroma_db"),
        paths.get("backups_dir", "data/backups"),
        paths.get("logs_dir", "logs"),
        paths.get("test_documents_dir", "tests/test_documents"),
    ]

    for directory in directories:
        if directory:
            os.makedirs(directory, exist_ok=True)


def create_backup_filename(base_name: str = "alp_backup") -> str:
    """
    Generate a unique backup filename with current date and time.

    Creates filenames like: alp_backup_20240115_143045.enc

    Args:
        base_name: Base name for the backup file

    Returns:
        Backup filename with timestamp and .enc extension
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{base_name}_{timestamp}.enc"
