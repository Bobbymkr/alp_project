"""
Utility Functions for ALP
Version: 1.0
Description: Helper functions for logging, file operations, and system utilities
"""

import logging
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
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


def setup_logging(config: Dict[str, Any]) -> logging.Logger:
    """
    Set up the logging system based on configuration.
    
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
    
    # Test banner
    display_banner()

