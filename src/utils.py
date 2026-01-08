"""
Utility Functions for ALP
Version: 1.0
Description: Helper functions for logging, file operations, and system utilities
"""

import logging
import os
import yaml
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to the configuration file
        
    Returns:
        Dictionary containing configuration settings
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is malformed
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        return config
    except FileNotFoundError:
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error parsing configuration file: {e}")


def setup_logging(log_file_path: str) -> None:
    """
    Set up logging system to write to a file.
    
    Day 8: Basic logging setup function.
    Configures logging to write to a file with INFO level and standard format.
    Acts as a "Black Box" recorder for the software.
    
    Args:
        log_file_path: Path to the log file (e.g., "logs/alp.log")
        
    Example:
        >>> setup_logging("logs/alp.log")
        >>> logging.info("Test message")
    """
    # Ensure logs directory exists
    log_dir = os.path.dirname(log_file_path)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Configure logging
    # Level: INFO (as specified in Day 8 instructions)
    # Format: %(asctime)s - %(levelname)s - %(message)s (as specified)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file_path, encoding='utf-8')
        ]
    )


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
    log_config = config.get('logging', {})
    log_file = log_config.get('log_file', 'logs/alp.log')
    log_level = log_config.get('log_level', 'INFO')
    log_format = log_config.get('log_format', 
                                 '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Ensure logs directory exists
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()  # Also log to console
        ]
    )
    
    logger = logging.getLogger('ALP')
    logger.info("Logging system initialized")
    return logger


def ensure_directories_exist(config: Dict[str, Any]) -> None:
    """
    Ensure all required directories exist.
    
    Args:
        config: Configuration dictionary containing paths
    """
    paths = config.get('paths', {})
    
    directories = [
        paths.get('data_dir', 'data'),
        paths.get('new_books_dir', 'data/new_books'),
        paths.get('chroma_db_dir', 'data/chroma_db'),
        paths.get('backups_dir', 'data/backups'),
        paths.get('logs_dir', 'logs'),
        paths.get('test_documents_dir', 'tests/test_documents'),
    ]
    
    for directory in directories:
        if directory:
            os.makedirs(directory, exist_ok=True)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent path traversal attacks.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename safe for file operations
    """
    # Remove path components, keep only the filename
    filename = os.path.basename(filename)
    
    # Remove or replace dangerous characters
    dangerous_chars = ['..', '/', '\\', '\0']
    for char in dangerous_chars:
        filename = filename.replace(char, '_')
    
    return filename


def log_failed_file(filepath: str, error_message: str, config: Dict[str, Any]) -> None:
    """
    Log a failed file processing attempt.
    This implements the FAIL-SOFT policy from the project rules.
    
    Args:
        filepath: Path to the file that failed
        error_message: Description of the error
        config: Configuration dictionary
    """
    logger = logging.getLogger('ALP')
    logger.error(f"Failed to process file: {filepath} - Error: {error_message}")
    
    # Also append to the failed processing log
    failed_log = config.get('logging', {}).get('failed_processing_log', 
                                                'logs/failed_processing.txt')
    
    # Ensure directory exists
    log_dir = os.path.dirname(failed_log)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(failed_log, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {filepath} - {error_message}\n")


def get_file_size_mb(filepath: str) -> float:
    """
    Get file size in megabytes.
    
    Args:
        filepath: Path to the file
        
    Returns:
        File size in MB
    """
    try:
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        return round(size_mb, 2)
    except OSError:
        return 0.0


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Format a timestamp for display or logging.
    
    Args:
        dt: Datetime object (uses current time if None)
        
    Returns:
        Formatted timestamp string
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def validate_pdf_file(filepath: str) -> bool:
    """
    Validate that a file exists and is a PDF.
    
    Args:
        filepath: Path to the file
        
    Returns:
        True if file is valid PDF, False otherwise
    """
    if not os.path.exists(filepath):
        return False
    
    if not os.path.isfile(filepath):
        return False
    
    # Check file extension
    if not filepath.lower().endswith('.pdf'):
        return False
    
    # Check file is not empty
    if os.path.getsize(filepath) == 0:
        return False
    
    return True


def count_files_in_directory(directory: str, extension: str = '.pdf') -> int:
    """
    Count files with specific extension in a directory.
    
    Args:
        directory: Directory path
        extension: File extension to count (default: .pdf)
        
    Returns:
        Number of matching files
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
    Create a timestamped backup filename.
    
    Args:
        base_name: Base name for the backup file
        
    Returns:
        Backup filename with timestamp
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{base_name}_{timestamp}.enc"


def display_banner() -> None:
    """
    Display the ALP welcome banner.
    """
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     AUTONOMOUS LEARNING PARTNER (ALP)                    ║
    ║     Your Personal Second Brain                           ║
    ║     Version 1.0                                          ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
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
    except IOError as e:
        raise IOError(f"Cannot read file {filepath}: {e}")
    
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
                "total_processing_time_seconds": 0.0
            }
        }
    
    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        # If file is corrupted, return empty structure
        logging.getLogger('ALP').warning(f"Error loading processing history: {e}. Starting fresh.")
        return {
            "version": "1.0",
            "last_updated": format_timestamp(),
            "processed_files": [],
            "statistics": {
                "total_files_processed": 0,
                "successful": 0,
                "failed": 0,
                "total_chunks_created": 0,
                "total_processing_time_seconds": 0.0
            }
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
    history['last_updated'] = format_timestamp()
    
    # Write atomically (prevents corruption on interruption)
    temp_file = history_file + '.tmp'
    try:
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        
        # Atomic rename (works on both Windows and Unix)
        if os.path.exists(history_file):
            os.replace(temp_file, history_file)
        else:
            os.rename(temp_file, history_file)
    except IOError as e:
        # Clean up temp file on error
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass
        raise IOError(f"Cannot save processing history: {e}")


def add_processing_record(file_path: str, status: str, config: Dict[str, Any], **kwargs) -> None:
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
        **kwargs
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
    
    history['processed_files'].append(record)
    
    # Update statistics
    stats = history['statistics']
    stats['total_files_processed'] += 1
    
    if status == 'success':
        stats['successful'] += 1
        stats['total_chunks_created'] += kwargs.get('chunks_created', 0)
    else:
        stats['failed'] += 1
    
    stats['total_processing_time_seconds'] += kwargs.get('processing_time_seconds', 0.0)
    
    # Save updated history
    save_processing_history(history)


def get_device_and_model():
    """
    Auto-detect device (CPU/GPU) and select appropriate model.
    
    Week 5: Flexible MVP Strategy
    - Detects if CUDA (GPU) is available
    - Selects appropriate model based on hardware:
      * GPU: meta-llama/Meta-Llama-3-8B-Instruct (Fast, 8B parameters)
      * CPU: TinyLlama/TinyLlama-1.1B-Chat-v1.0 (Slower, but works on laptop)
    
    This enables the system to work on both:
    - College GPU servers (fast processing)
    - Personal laptops (slower but functional)
    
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
        
        if torch.cuda.is_available():
            device = "cuda"
            model_name = "meta-llama/Meta-Llama-3-8B-Instruct"
            logging.getLogger('ALP').info(f"GPU detected - Using {model_name}")
            print(f"✓ GPU Detected - Using Device: {device}")
            print(f"✓ Model: {model_name} (Fast Mode)")
        else:
            device = "cpu"
            model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
            logging.getLogger('ALP').info(f"CPU mode - Using {model_name}")
            print(f"✓ CPU Mode - Using Device: {device}")
            print(f"✓ Model: {model_name} (Laptop-Friendly Mode)")
            print(f"⚠ Note: CPU processing will be slower (3-5 minutes per document)")
        
        return device, model_name
        
    except ImportError:
        # PyTorch not available - default to CPU with TinyLlama
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger('ALP').warning("PyTorch not available - defaulting to CPU mode")
        print(f"⚠ PyTorch not detected - Using Device: {device}")
        print(f"✓ Model: {model_name}")
        return device, model_name
    except Exception as e:
        # Any other error - fail-soft to CPU
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger('ALP').error(f"Error detecting device: {e} - defaulting to CPU")
        print(f"⚠ Error detecting GPU - Using Device: {device}")
        print(f"✓ Model: {model_name}")
        return device, model_name


if __name__ == "__main__":
    # Test utilities
    print("Testing ALP Utilities...")
    
    # Test config loading
    try:
        config = load_config()
        print("✓ Config loaded successfully")
    except Exception as e:
        print(f"✗ Config loading failed: {e}")
    
    # Test filename sanitization
    test_filename = "../../../etc/passwd"
    sanitized = sanitize_filename(test_filename)
    print(f"✓ Sanitized '{test_filename}' to '{sanitized}'")
    
    # Test device detection
    print("\nTesting device detection:")
    device, model = get_device_and_model()
    print(f"✓ Detected: {device} with {model}")
    
    # Test banner
    display_banner()

