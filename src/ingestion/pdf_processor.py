"""
PDF Processor Module for ALP

Extracted from src/ingest.py for modular architecture.
Handles PDF text extraction and metadata retrieval.

This module provides:
- PDF text extraction with page number preservation
- PDF metadata extraction
- PDF validation

Dependencies:
- PyMuPDF (fitz) for PDF processing
- src.utils for validation and logging utilities
"""

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

# PyMuPDF for PDF processing
try:
    import fitz  # PyMuPDF

    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logging.warning("PyMuPDF (fitz) not available. PDF processing will not work.")

# Import utilities from src.utils
try:
    from src.utils import (
        get_file_size_mb,
        log_failed_file,
        sanitize_filename,
        validate_pdf_file,
    )
except ImportError as e:
    logging.warning(f"Could not import from src.utils: {e}")

    # Fallback implementations
    def validate_pdf_file(pdf_path: str) -> bool:
        """Validate PDF file exists and has .pdf extension."""
        if not os.path.exists(pdf_path):
            return False
        if not pdf_path.lower().endswith(".pdf"):
            return False
        return True

    def sanitize_filename(filename: str) -> str:
        """Basic filename sanitization."""
        return os.path.basename(filename)

    def log_failed_file(file_path: str, error_msg: str, config: Dict[str, Any]) -> None:
        """Log failed file processing."""
        logging.error(f"Failed to process {file_path}: {error_msg}")

    def get_file_size_mb(file_path: str) -> float:
        """Get file size in MB."""
        if not os.path.exists(file_path):
            return 0.0
        return os.path.getsize(file_path) / (1024 * 1024)


class PDFProcessor:
    """
    Extracts text and information from PDF files.

    This class reads PDF files and pulls out the text content so we can
    learn from it. Think of it as a "PDF reader" that converts book pages
    into text that the computer can understand.

    It handles problems gracefully (fail-soft):
    - If one page fails, it continues with other pages
    - If a PDF is corrupted, it logs the error and moves on
    - If a PDF is password-protected, it skips it

    Responsibilities:
    - Check if PDF files are valid before processing
    - Extract text from each page
    - Get metadata (title, author, page count)
    - Handle errors without crashing the system

    Example:
        >>> processor = PDFProcessor(config, logger)
        >>> text_pages = processor.extract_text("book.pdf")
        >>> if text_pages:
        ...     print(f"Extracted {len(text_pages)} pages")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize PDF processor.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger

    def extract_text(self, pdf_path: str) -> Optional[List[Tuple[str, int]]]:
        """
        Extract text from PDF file, preserving page numbers.

        Uses:
        - validate_pdf_file() from src.utils
        - sanitize_filename() from src.utils
        - log_failed_file() from src.utils on errors

        Implements fail-soft: logs errors and returns None instead of crashing.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of tuples (text_content, page_number) where page_number is 1-indexed,
            or None on error. Each tuple represents one page of the PDF.
        """
        if not PYMUPDF_AVAILABLE:
            error_msg = (
                "PyMuPDF (fitz) not available. Install with: pip install pymupdf"
            )
            self.logger.error(error_msg)
            log_failed_file(pdf_path, error_msg, self.config)
            return None

        # Validate PDF file first (uses existing utility)
        if not self.validate_pdf(pdf_path):
            error_msg = "PDF file validation failed"
            self.logger.error(f"{error_msg}: {pdf_path}")
            log_failed_file(pdf_path, error_msg, self.config)
            return None

        # Sanitize filename for security (uses existing utility)
        safe_filename = sanitize_filename(pdf_path)
        self.logger.debug(f"Extracting text from: {safe_filename}")

        try:
            # Open PDF document
            doc = fitz.open(pdf_path)

            # Extract text page by page (handles large files better)
            # Return list of (text_content, page_number) tuples to preserve page numbers
            page_data = []
            for page_num in range(len(doc)):
                try:
                    page = doc[page_num]
                    page_text = page.get_text()

                    if page_text.strip():  # Only add non-empty pages
                        # Store as tuple: (text_content, page_number)
                        # page_number is 1-indexed (page 1, 2, 3...)
                        page_data.append((page_text, page_num + 1))
                except Exception as page_error:
                    # Log page error but continue with other pages (fail-soft)
                    self.logger.warning(
                        f"Error extracting page {page_num} from {pdf_path}: {page_error}"
                    )
                    continue

            doc.close()

            # Return list of page tuples
            if page_data:
                self.logger.info(
                    f"Successfully extracted text from {pdf_path} ({len(page_data)} pages)"
                )
                return page_data
            else:
                error_msg = "No text extracted from PDF (may be image-only or empty)"
                self.logger.warning(f"{error_msg}: {pdf_path}")
                log_failed_file(pdf_path, error_msg, self.config)
                return None

        except fitz.FileDataError as e:
            # Corrupted PDF file
            error_msg = f"PDF file is corrupted: {str(e)}"
            self.logger.error(f"{error_msg}: {pdf_path}")
            log_failed_file(pdf_path, error_msg, self.config)
            return None

        except fitz.PasswordError:
            # Encrypted/Password-protected PDF
            error_msg = "PDF is password-protected (encrypted)"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            log_failed_file(pdf_path, error_msg, self.config)
            return None

        except Exception as e:
            # Any other error
            error_msg = f"Unexpected error extracting text: {str(e)}"
            self.logger.error(f"{error_msg}: {pdf_path}")
            log_failed_file(pdf_path, error_msg, self.config)
            return None

    def extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract PDF metadata (title, author, page count, etc.).

        Implements fail-soft: returns minimal metadata on error.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dictionary with metadata fields:
            - title: PDF title
            - author: PDF author
            - subject: PDF subject
            - creator: PDF creator
            - producer: PDF producer
            - creation_date: Creation date
            - modification_date: Modification date
            - page_count: Number of pages
            - file_size_mb: File size in MB
            - file_path: Original file path
        """
        if not PYMUPDF_AVAILABLE:
            # Return minimal metadata if PyMuPDF not available
            return {
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None,
                "page_count": 0,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

        # Validate PDF first
        if not self.validate_pdf(pdf_path):
            error_msg = "PDF validation failed"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return {
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None,
                "page_count": 0,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

        try:
            # Open PDF document
            doc = fitz.open(pdf_path)

            # Extract metadata
            metadata = doc.metadata

            # Get page count
            page_count = len(doc)

            doc.close()

            # Format dates (PyMuPDF returns as strings)
            creation_date = metadata.get("creationDate", "")
            mod_date = metadata.get("modDate", "")

            result = {
                "title": metadata.get("title", "").strip() or None,
                "author": metadata.get("author", "").strip() or None,
                "subject": metadata.get("subject", "").strip() or None,
                "creator": metadata.get("creator", "").strip() or None,
                "producer": metadata.get("producer", "").strip() or None,
                "creation_date": creation_date if creation_date else None,
                "modification_date": mod_date if mod_date else None,
                "page_count": page_count,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

            self.logger.debug(f"Extracted metadata from {pdf_path}: {page_count} pages")
            return result

        except fitz.FileDataError as e:
            # Corrupted PDF
            error_msg = f"PDF file is corrupted: {str(e)}"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return {
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None,
                "page_count": 0,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

        except fitz.PasswordError:
            # Encrypted PDF
            error_msg = "PDF is password-protected (encrypted)"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return {
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None,
                "page_count": 0,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

        except Exception as e:
            # Any other error
            error_msg = f"Error extracting metadata: {str(e)}"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return {
                "title": None,
                "author": None,
                "subject": None,
                "creator": None,
                "producer": None,
                "creation_date": None,
                "modification_date": None,
                "page_count": 0,
                "file_size_mb": get_file_size_mb(pdf_path),
                "file_path": pdf_path,
            }

    def validate_pdf(self, pdf_path: str) -> bool:
        """
        Validate PDF before processing.

        Uses validate_pdf_file() from src.utils.

        Args:
            pdf_path: Path to PDF file

        Returns:
            True if PDF is valid, False otherwise
        """
        # Use existing utility
        return validate_pdf_file(pdf_path)

    def get_page_count(self, pdf_path: str) -> int:
        """
        Get number of pages in PDF.

        Implements fail-soft: returns 0 on error instead of crashing.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Number of pages, 0 on error
        """
        if not PYMUPDF_AVAILABLE:
            self.logger.warning(
                f"PyMuPDF not available, cannot get page count: {pdf_path}"
            )
            return 0

        # Validate PDF first
        if not self.validate_pdf(pdf_path):
            self.logger.warning(
                f"PDF validation failed, cannot get page count: {pdf_path}"
            )
            return 0

        try:
            # Open PDF document
            doc = fitz.open(pdf_path)
            page_count = len(doc)
            doc.close()

            self.logger.debug(f"PDF {pdf_path} has {page_count} pages")
            return page_count

        except fitz.FileDataError as e:
            # Corrupted PDF
            error_msg = f"PDF file is corrupted: {str(e)}"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return 0

        except fitz.PasswordError:
            # Encrypted PDF
            error_msg = "PDF is password-protected (encrypted)"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return 0

        except Exception as e:
            # Any other error
            error_msg = f"Error getting page count: {str(e)}"
            self.logger.warning(f"{error_msg}: {pdf_path}")
            return 0


def create_pdf_processor(
    config: Dict[str, Any], logger: logging.Logger
) -> PDFProcessor:
    """
    Factory function to create PDFProcessor instance.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        PDFProcessor instance
    """
    return PDFProcessor(config, logger)
