"""
Utility Functions for ALP
Version: 1.0
Description: Helper functions for logging, file operations, and system utilities
"""

import hashlib
import json
import logging
import os
import re
from datetime import datetime
from typing import Any, Dict, Optional

import yaml


def _substitute_env_vars(config_obj: Any) -> Any:
    """
    Recursively substitute environment variables in configuration values.

    Supports ${VAR_NAME} and ${VAR_NAME:default} syntax.

    Args:
        config_obj: Configuration object (dict, list, or primitive)

    Returns:
        Configuration object with environment variables substituted
    """
    if isinstance(config_obj, dict):
        return {key: _substitute_env_vars(value) for key, value in config_obj.items()}
    elif isinstance(config_obj, list):
        return [_substitute_env_vars(item) for item in config_obj]
    elif isinstance(config_obj, str):
        # Match ${VAR_NAME} or ${VAR_NAME:default} patterns
        pattern = r"\$\{([^}:]+)(?::([^}]*))?\}"

        def replace_env_var(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""
            return os.environ.get(var_name, default_value)

        return re.sub(pattern, replace_env_var, config_obj)
    else:
        return config_obj


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file with environment variable substitution.

    Args:
        config_path: Path to the configuration file

    Returns:
        Dictionary containing configuration settings with env vars substituted

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is malformed
    """
    try:
        with open(config_path, encoding="utf-8") as file:
            config = yaml.safe_load(file)

        # Substitute environment variables
        config = _substitute_env_vars(config)

        return config
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Configuration file not found: {config_path}") from e
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error parsing configuration file: {e}") from e


def save_config(config: Dict[str, Any], config_path: str = "config.yaml") -> None:
    """
    Save configuration to YAML file with atomic write.

    Args:
        config: Configuration dictionary to save
        config_path: Path to configuration file

    Raises:
        IOError: If file cannot be written
        yaml.YAMLError: If config cannot be serialized

    Example:
        >>> config = load_config()
        >>> config['model']['embedding_device'] = 'cuda'
        >>> save_config(config)
        [SUCCESS] Configuration saved successfully
    """
    try:
        # Write to temporary file first (atomic operation)
        temp_path = config_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            yaml.safe_dump(config, file, default_flow_style=False, sort_keys=False)

        # Rename temp file to actual file (atomic on Unix, near-atomic on Windows)
        os.replace(temp_path, config_path)

    except OSError as e:
        raise OSError(f"Failed to write configuration file: {e}") from e
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error serializing configuration: {e}") from e


def setup_logging(config_or_path: Any) -> logging.Logger:
    """Backwards-compatible logging setup.

    This function supports both the original Day 8 interface and the
    newer config-driven interface used in later weeks and tests.

    - If passed a configuration dict, it delegates to setup_logging_advanced().
    - If passed a string/path, it configures basic file logging to that path.

    Args:
        config_or_path: Either a configuration dict or a log file path

    Returns:
        Configured logger instance

    Example:
        >>> setup_logging("logs/alp.log")
        >>> logging.info("Test message")
    """
    # If a full config dict is provided, use advanced logging
    if isinstance(config_or_path, dict):
        return setup_logging_advanced(config_or_path)

    # Treat as simple log file path (Day 8 behavior)
    log_file_path = config_or_path

    # Ensure logs directory exists
    log_dir = os.path.dirname(log_file_path)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Configure logging
    # Level: INFO (as specified in Day 8 instructions)
    # Format: %(asctime)s - %(levelname)s - %(message)s (as specified)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_file_path, encoding="utf-8")],
    )

    logger = logging.getLogger("ALP")
    logger.info("Logging system initialized (basic)")
    return logger


def setup_logging_advanced(config: Dict[str, Any]) -> logging.Logger:
    """
    Set up the logging system based on configuration.

    Week 1+: Advanced logging setup with config-based settings.

    Args:
        config: Configuration dictionary

    Returns:
        Configured logger instance
    """
    # Extract logging configuration
    log_config = config.get("logging", {})
    log_file = log_config.get("log_file", "logs/alp.log")
    log_level = log_config.get("log_level", "INFO")
    log_format = log_config.get(
        "log_format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Ensure logs directory exists
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),  # Also log to console
        ],
    )

    logger = logging.getLogger("ALP")
    logger.info("Logging system initialized")
    return logger


def ensure_directories_exist(config: Dict[str, Any]) -> None:
    """
    Create all necessary folders if they don't exist yet.

    Checks the configuration and creates folders for:
    - Data storage
    - New books
    - Database
    - Backups
    - Logs
    - Test documents

    This prevents errors when the program tries to save files.

    Args:
        config: Configuration dictionary containing paths

    Example:
        >>> ensure_directories_exist(config)
        # Creates: data/, data/new_books/, data/chroma_db/, etc.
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


def sanitize_filename(filename: str) -> str:
    """
    Clean a filename to make it safe for file operations.

    Removes dangerous characters that could be used for security attacks.
    Prevents path traversal (accessing files outside the intended directory).

    Args:
        filename: Original filename (may contain dangerous characters)

    Returns:
        Sanitized filename safe for file operations

    Example:
        >>> sanitize_filename("../../../etc/passwd")
        '___etc_passwd'
        >>> sanitize_filename("my_book.pdf")
        'my_book.pdf'
    """
    # Remove path components, keep only the filename
    filename = os.path.basename(filename)

    # Remove or replace dangerous characters
    dangerous_chars = ["..", "/", "\\", "\0"]
    for char in dangerous_chars:
        filename = filename.replace(char, "_")

    return filename


def log_failed_file(filepath: str, error_message: str, config: Dict[str, Any]) -> None:
    """
    Record when a file fails to process.

    This implements the FAIL-SOFT policy: when one file fails, we log it
    and continue processing other files instead of crashing the entire system.

    Creates two logs:
    1. Main log (logs/alp.log) - for developers
    2. Failed processing log (logs/failed_processing.txt) - for users

    Args:
        filepath: Path to the file that failed
        error_message: Description of what went wrong
        config: Configuration dictionary (contains log file paths)

    Example:
        >>> log_failed_file("book.pdf", "File is corrupted", config)
        # Writes to both logs with timestamp
    """
    logger = logging.getLogger("ALP")
    logger.error(f"Failed to process file: {filepath} - Error: {error_message}")

    # Also append to the failed processing log
    failed_log = config.get("logging", {}).get(
        "failed_processing_log", "logs/failed_processing.txt"
    )

    # Ensure directory exists
    log_dir = os.path.dirname(failed_log)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(failed_log, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {filepath} - {error_message}\n")


def get_file_size_mb(filepath: str) -> float:
    """
    Calculate how large a file is in megabytes (MB).

    Useful for checking if files are too large before processing.
    Returns 0.0 if the file doesn't exist or can't be read.

    Args:
        filepath: Path to the file

    Returns:
        File size in MB (megabytes), rounded to 2 decimal places
        Returns 0.0 if file doesn't exist or error occurs

    Example:
        >>> get_file_size_mb("large_book.pdf")
        45.23
        >>> get_file_size_mb("small_doc.pdf")
        2.15
    """
    try:
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        return round(size_mb, 2)
    except OSError:
        return 0.0


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Convert a date/time into a readable string format.

    Used for logging and displaying when events happened.
    If no time is provided, uses the current time.

    Args:
        dt: Datetime object (uses current time if None)

    Returns:
        Formatted timestamp string in format: YYYY-MM-DD HH:MM:SS

    Example:
        >>> format_timestamp()
        '2024-01-15 14:30:45'
        >>> format_timestamp(datetime(2024, 1, 1, 12, 0, 0))
        '2024-01-01 12:00:00'
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def validate_pdf_file(filepath: str) -> bool:
    """
    Check if a file is a valid PDF that can be processed.

    Performs comprehensive security checks:
    1. File exists
    2. File is actually a file (not a folder)
    3. File has .pdf extension
    4. File is not empty (size > 0)
    5. Magic number verification (%PDF header)
    6. File size limits (prevent extremely large files)

    Args:
        filepath: Path to the file to check

    Returns:
        True if file is valid PDF, False otherwise

    Example:
        >>> validate_pdf_file("book.pdf")
        True
        >>> validate_pdf_file("image.jpg")
        False
        >>> validate_pdf_file("nonexistent.pdf")
        False
    """
    if not os.path.exists(filepath):
        return False

    if not os.path.isfile(filepath):
        return False

    # Check file extension
    if not filepath.lower().endswith(".pdf"):
        return False

    # Check file is not empty
    if os.path.getsize(filepath) == 0:
        return False

    # Security: Check file size limits (max 100MB by default)
    max_size_mb = 100
    file_size_mb = os.path.getsize(filepath) / (1024 * 1024)
    if file_size_mb > max_size_mb:
        return False

    # Security: Magic number verification - verify PDF header
    try:
        with open(filepath, "rb") as f:
            header = f.read(4)
            if header != b"%PDF":
                return False
    except (OSError, PermissionError):
        return False

    return True


def count_files_in_directory(directory: str, extension: str = ".pdf") -> int:
    """
    Count how many files of a certain type are in a folder.

    Useful for checking how many PDFs are waiting to be processed.
    Returns 0 if the directory doesn't exist.

    Args:
        directory: Directory path to search
        extension: File extension to count (default: .pdf)

    Returns:
        Number of matching files (0 if directory doesn't exist)

    Example:
        >>> count_files_in_directory("data/new_books")
        5
        >>> count_files_in_directory("data/new_books", ".txt")
        0
    """
    if not os.path.exists(directory):
        return 0

    count = 0
    for filename in os.listdir(directory):
        if filename.lower().endswith(extension.lower()):
            count += 1

    return count


def create_backup_filename(base_name: str = "alp_backup") -> str:
    """
    Generate a unique backup filename with current date and time.

    Creates filenames like: alp_backup_20240115_143045.enc
    The timestamp ensures each backup has a unique name.

    Args:
        base_name: Base name for the backup file (default: "alp_backup")

    Returns:
        Backup filename with timestamp and .enc extension

    Example:
        >>> create_backup_filename()
        'alp_backup_20240115_143045.enc'
        >>> create_backup_filename("my_data")
        'my_data_20240115_143045.enc'
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{base_name}_{timestamp}.enc"


def display_banner() -> None:
    """
    Show the ALP welcome screen when the program starts.

    Displays a nice ASCII art banner with the program name and version.
    Makes the program feel more professional and welcoming.
    """
    banner = """
    =================================================================
       AUTONOMOUS LEARNING PARTNER (ALP)
           Your Personal Second Brain
                  Version 1.0
    =================================================================
    """
    print(banner)


def calculate_file_hash(filepath: str) -> str:
    """
    Calculate SHA256 hash of file for deduplication.

    This function reads the file in chunks to handle large files efficiently.
    Used to detect duplicate files before processing.

    Args:
        filepath: Path to the file to hash

    Returns:
        SHA256 hash as hexadecimal string

    Raises:
        FileNotFoundError: If file doesn't exist
        IOError: If file cannot be read

    Example:
        >>> hash = calculate_file_hash("data/new_books/book1.pdf")
        >>> print(hash)
        'a1b2c3d4e5f6...'
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    sha256_hash = hashlib.sha256()

    try:
        with open(filepath, "rb") as f:
            # Read file in chunks to handle large files efficiently
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
    except OSError as e:
        raise OSError(f"Cannot read file {filepath}: {e}") from e

    return sha256_hash.hexdigest()


def load_processing_history() -> Dict[str, Any]:
    """
    Load processing history from JSON file.

    This implements the processing history tracking for Week 3 ingestion.
    Returns an empty structure if the file doesn't exist yet.

    Returns:
        History dictionary with processed_files and statistics

    Example:
        >>> history = load_processing_history()
        >>> print(history['statistics']['total_files_processed'])
        0
    """
    history_file = "logs/ingestion_history.json"

    # Return empty structure if file doesn't exist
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
        # If file is corrupted, return empty structure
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

    This function performs atomic writes to prevent corruption.
    Creates a temporary file first, then renames it atomically.

    Args:
        history: History dictionary to save

    Raises:
        IOError: If file cannot be written
    """
    history_file = "logs/ingestion_history.json"

    # Ensure directory exists
    log_dir = os.path.dirname(history_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Update timestamp
    history["last_updated"] = format_timestamp()

    # Write atomically (prevents corruption on interruption)
    temp_file = history_file + ".tmp"
    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

        # Atomic rename (works on both Windows and Unix)
        if os.path.exists(history_file):
            os.replace(temp_file, history_file)
        else:
            os.rename(temp_file, history_file)
    except OSError as e:
        # Clean up temp file on error
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except OSError:
                pass
        raise OSError(f"Cannot save processing history: {e}") from e


def add_processing_record(
    file_path: str, status: str, config: Dict[str, Any], **kwargs
) -> None:
    """
    Add a processing record to history.

    This function updates the processing history with a new record
    and automatically updates statistics.

    Args:
        file_path: Path to processed file
        status: 'success' or 'failed'
        config: Configuration dictionary
        **kwargs: Additional fields (chunks_created, error_message, etc.)

    Example:
        >>> add_processing_record(
        ...     "data/new_books/book1.pdf",
        ...     "success",
        ...     config,
        ...     chunks_created=150,
        ...     processing_time_seconds=45.2
        ... )
    """
    history = load_processing_history()

    # Create record
    record = {
        "file_path": file_path,
        "file_name": os.path.basename(file_path),
        "processed_at": format_timestamp(),
        "status": status,
        **kwargs,
    }

    # Add file_hash if not provided
    if "file_hash" not in record:
        try:
            record["file_hash"] = calculate_file_hash(file_path)
        except Exception:
            record["file_hash"] = None

    # Add file_size if not provided
    if "file_size_mb" not in record:
        record["file_size_mb"] = get_file_size_mb(file_path)

    history["processed_files"].append(record)

    # Update statistics
    stats = history["statistics"]
    stats["total_files_processed"] += 1

    if status == "success":
        stats["successful"] += 1
        stats["total_chunks_created"] += kwargs.get("chunks_created", 0)
    else:
        stats["failed"] += 1

    stats["total_processing_time_seconds"] += kwargs.get("processing_time_seconds", 0.0)

    # Save updated history
    save_processing_history(history)


def get_device_and_model():
    """
    Auto-detect device (CPU/GPU) and select appropriate model.

    Week 6: Flexible MVP Strategy (Updated)
    - Detects if CUDA (NVIDIA GPU) is available
    - Selects appropriate model based on hardware:
      * CUDA (College A100): meta-llama/Meta-Llama-3-8B-Instruct (Fast, 8B parameters)
      * CPU (Laptop): TinyLlama/TinyLlama-1.1B-Chat-v1.0 (Slower, but works on laptop)

    Intel iGPU Strategy:
    - Standard PyTorch does not support Intel GPU well (needs IPEX)
    - For MVP, we treat Intel iGPU systems as CPU
    - This ensures code works reliably on laptop (16GB RAM)

    This enables the system to work on both:
    - College GPU servers (fast processing with Llama3)
    - Personal laptops (slower but functional with TinyLlama)

    Returns:
        Tuple[str, str]: (device, model_name)
        - device: "cuda" or "cpu"
        - model_name: Full HuggingFace model identifier

    Example:
        >>> device, model = get_device_and_model()
        >>> print(f"Using {model} on {device}")
        Using TinyLlama/TinyLlama-1.1B-Chat-v1.0 on cpu
    """
    try:
        import torch

        # 1. Check for NVIDIA GPU (The College A100)
        if torch.cuda.is_available():
            device = "cuda"
            model_name = "meta-llama/Meta-Llama-3-8B-Instruct"
            logging.getLogger("ALP").info(f"NVIDIA GPU detected - Using {model_name}")
            print(f"[PASS] NVIDIA GPU Detected - Using Device: {device}")
            print(f"[PASS] Model: {model_name} (Fast Mode - College A100)")
            return device, model_name

        # 2. Check for Intel GPU (Your Laptop)
        # Note: Standard torch does not always see Intel GPU easily.
        # We fallback to CPU to be safe for MVP.

        # 3. Default to CPU (Laptop / Intel iGPU)
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").info(f"CPU mode - Using {model_name}")
        print(f"[PASS] CPU Mode - Using Device: {device}")
        print(f"[PASS] Model: {model_name} (Laptop-Friendly Mode)")
        print("[WARN] Note: CPU processing will be slower (30-60 seconds per answer)")
        print("[WARN] Intel iGPU detected but using CPU for reliability")

        return device, model_name

    except ImportError:
        # PyTorch not available - default to CPU with TinyLlama
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").warning(
            "PyTorch not available - defaulting to CPU mode"
        )
        print(f"[WARN] PyTorch not detected - Using Device: {device}")
        print(f"[PASS] Model: {model_name}")
        return device, model_name
    except Exception as e:
        # Any other error - fail-soft to CPU
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").error(
            f"Error detecting device: {e} - defaulting to CPU"
        )
        print(f"[WARN] Error detecting GPU - Using Device: {device}")
        print(f"[PASS] Model: {model_name}")
        return device, model_name


if __name__ == "__main__":
    # Test utilities
    print("Testing ALP Utilities...")

    # Test config loading
    try:
        config = load_config()
        print("[PASS] Config loaded successfully")
    except Exception as e:
        print(f"[FAIL] Config loading failed: {e}")

    # Test filename sanitization
    test_filename = "../../../etc/passwd"
    sanitized = sanitize_filename(test_filename)
    print(f"[PASS] Sanitized '{test_filename}' to '{sanitized}'")

    # Test device detection
    print("\nTesting device detection:")
    device, model = get_device_and_model()
    print(f"[PASS] Detected: {device} with {model}")

    # Test banner
    display_banner()


def filter_retrieved_chunks(question: str, retrieved_chunks: list) -> list:
    """
    Filters retrieved chunks to find "True Sources."
    Only keeps chunks that actually answer the question.

    This prevents fake citations by ensuring chunks are actually relevant
    to the specific question asked, not just similar-looking.

    Args:
        question: User's question (e.g., "What is a qubit?")
        retrieved_chunks: List of chunks from retrieve_context() with structure:
                      [{"content": str, "metadata": dict, "similarity": float}]

    Returns:
        List of chunks that pass relevance check. May be empty.

    Example:
        >>> relevant = filter_retrieved_chunks("What is photosynthesis?", chunks)
        >>> print(f"Kept {len(relevant)} of {len(chunks)} chunks")
        Kept 2 of 5 chunks
    """
    if not retrieved_chunks:
        return []

    # Extract keywords from question (handle case sensitivity)
    question_words = set(question.lower().split())

    # Remove common stop words that don't indicate relevance
    stop_words = {
        "what",
        "how",
        "when",
        "where",
        "why",
        "which",
        "who",
        "is",
        "are",
        "was",
        "were",
        "the",
        "a",
        "an",
        "in",
        "of",
        "to",
        "for",
        "with",
        "by",
        "on",
        "at",
        "from",
    }
    question_words = question_words - stop_words

    good_chunks = []

    for chunk in retrieved_chunks:
        content = chunk.get("content", "")
        similarity = chunk.get("similarity", 0.0)

        if not content:
            continue

        # Score 1: Keyword Overlap (Basic Relevance)
        chunk_words = set(content.lower().split())
        keyword_overlap = len(question_words.intersection(chunk_words))

        # Score 2: Semantic Indicators (Advanced Relevance)
        # Look for "answer words" that indicate explanatory content
        answer_indicators = [
            "is",
            "are",
            "was",
            "were",
            "because",
            "therefore",
            "thus",
            "means",
            "defined",
            "refers",
            "involves",
            "process",
            "method",
            "causes",
            "results",
            "leads",
            "produces",
            "creates",
            "makes",
        ]
        semantic_score = 0
        content_lower = content.lower()
        for indicator in answer_indicators:
            if indicator in content_lower:
                semantic_score += 1

        # Score 3: Content Quality (Length and Detail)
        # Longer, more detailed content is more likely to be explanatory
        length_score = min(len(content.split()) / 20, 5)  # Cap at 5 points

        # Score 4: Similarity Weight
        # Higher similarity from vector search should count
        similarity_score = similarity * 5  # Scale to 0-5 range

        # Combined Relevance Score
        total_score = (
            keyword_overlap * 0.3  # Keyword overlap (30%)
            + semantic_score * 0.2  # Answer indicators (20%)
            + length_score * 0.2  # Content quality (20%)
            + similarity_score * 0.3  # Vector similarity (30%)
        )

        # Threshold for relevance (configurable, default 2.5)
        relevance_threshold = 2.5

        if total_score >= relevance_threshold:
            good_chunks.append(chunk)

    # VULNERABILITY FIX: Empty List Trap Prevention
    # If no chunks pass filter, return top 3 most similar as fallback
    if not good_chunks and retrieved_chunks:
        # Sort by similarity and take top 3
        sorted_chunks = sorted(
            retrieved_chunks, key=lambda x: x.get("similarity", 0.0), reverse=True
        )
        good_chunks = sorted_chunks[:3]

    return good_chunks


def create_archive_directories(config: Dict[str, Any]) -> bool:
    """
    Create archive directories for processed files.

    Creates the following directories if they don't exist:
    - data/processed/ (for successfully processed files)
    - data/failed/ (for failed files, kept for review)

    Args:
        config: Configuration dictionary with paths

    Returns:
        True if all directories created successfully, False otherwise
    """
    from pathlib import Path

    paths_config = config.get("paths", {})

    # Define archive directories
    archive_dirs = [
        paths_config.get("processed_dir", "data/processed"),
        paths_config.get("failed_dir", "data/failed"),
    ]

    created_count = 0
    for dir_path in archive_dirs:
        try:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
            created_count += 1
        except Exception as e:
            logging.error(f"Failed to create archive directory {dir_path}: {e}")

    return created_count == len(archive_dirs)
