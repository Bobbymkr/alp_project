"""
Marker-PDF Document Loader for ALP
Version: 1.0
Description: Layout-preserving PDF to Markdown conversion using marker

Handles documents with tables, charts, and multi-column layouts
using the marker-pdf library.
"""

import logging
import os
from typing import Any, Dict, Optional

from .base_vision_loader import BaseVisionLoader, VisionResult, ExtractionQuality

logger = logging.getLogger(__name__)

# Try to import marker for layout-preserving PDF conversion
try:
    from marker.convert import convert_single_pdf
    from marker.models import load_all_models

    MARKER_AVAILABLE = True
except ImportError:
    MARKER_AVAILABLE = False
    logger.warning("marker-pdf not available. Vision mode will not work.")

# PyMuPDF for fallback PDF processing
try:
    import fitz  # PyMuPDF

    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning(
        "PyMuPDF (fitz) not available. Standard PDF processing will not work."
    )


class MarkerVisionLoader(BaseVisionLoader):
    """
    Vision-based PDF loader that preserves document structure.

    Converts PDFs to Markdown format, maintaining:
    - Tables (converted to Markdown tables)
    - Headings (converted to Markdown headers)
    - Lists (converted to Markdown lists)
    - Multi-column layouts (properly sequenced)
    - Charts and figures (described in text)

    This allows the RAG system to understand the semantic structure
    of documents, not just extract raw text.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Marker Vision PDF Loader.

        Args:
            config: Configuration dictionary with vision settings
        """
        self.config = config or {}
        self.model_list = None
        self._models_loaded = False

        # Configuration options
        self.batch_multiplier = self.config.get("batch_multiplier", 2)
        self.max_pages = self.config.get("max_pages", None)
        self.start_page = self.config.get("start_page", None)
        self.lang = self.config.get("lang", None)

        logger.info("MarkerVisionLoader initialized")

    def is_available(self) -> bool:
        """
        Check if marker-pdf is available.

        Returns:
            True if marker-pdf is installed and models can be loaded
        """
        return MARKER_AVAILABLE

    def get_name(self) -> str:
        return "Marker-PDF"

    def _load_models(self) -> bool:
        """
        Load marker models on first use (lazy loading).

        Returns:
            True if models loaded successfully, False otherwise
        """
        if self._models_loaded:
            return True

        if not MARKER_AVAILABLE:
            logger.error("Cannot load vision models - marker-pdf not installed")
            return False

        try:
            logger.info("Loading marker models (this may take a moment)...")
            self.model_list = load_all_models()
            self._models_loaded = True
            logger.info("Marker models loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to load marker models: {e}")
            return False

    def load_document(self, file_path: str) -> VisionResult:
        """
        Load a PDF document with layout preservation.

        Args:
            file_path: Path to the PDF file

        Returns:
            VisionResult with extracted text and metadata

        Raises:
            FileNotFoundError: If the file does not exist
            ValueError: If the file is not a PDF
            RuntimeError: If vision processing fails and no fallback
        """
        # Validate input
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.lower().endswith(".pdf"):
            raise ValueError(f"File must be a PDF: {file_path}")

        logger.info(f"Loading document with Marker: {file_path}")

        warnings = []

        # Try vision mode first
        if MARKER_AVAILABLE:
            try:
                text = self._load_with_marker(file_path)
                pages_processed = self._get_page_count(file_path)

                return VisionResult(
                    text=text,
                    confidence=0.95,  # Marker is highly accurate
                    pages_processed=pages_processed,
                    warnings=warnings,
                    metadata={
                        "loader": "marker-pdf",
                        "pages_processed": pages_processed,
                    },
                )
            except Exception as e:
                logger.error(f"Marker processing failed: {e}")
                warnings.append(f"Marker failed: {str(e)}")

        # Fallback to standard PyMuPDF
        if PYMUPDF_AVAILABLE:
            logger.info("Falling back to PyMuPDF")
            text = self._load_with_pymupdf(file_path)
            pages_processed = self._get_page_count(file_path)

            return VisionResult(
                text=text,
                confidence=0.85,  # PyMuPDF has lower confidence
                pages_processed=pages_processed,
                warnings=warnings,
                metadata={"loader": "pymupdf", "pages_processed": pages_processed},
            )

        raise RuntimeError(
            "No PDF loader available. "
            "Install marker-pdf for vision mode or PyMuPDF for standard mode."
        )

    def _get_page_count(self, file_path: str) -> int:
        """Get total number of pages in PDF file."""
        try:
            import fitz

            doc = fitz.open(file_path)
            count = len(doc)
            doc.close()
            return count
        except:
            return 1

    def _load_with_marker(self, file_path: str) -> str:
        """
        Load PDF using marker for layout-preserving conversion.

        Args:
            file_path: Path to the PDF file

        Returns:
            Markdown-formatted text
        """
        if not self._load_models():
            raise RuntimeError("Failed to load marker models")

        logger.info(f"Converting PDF to Markdown with marker: {file_path}")

        try:
            # Convert PDF to Markdown
            full_text, images, out_meta = convert_single_pdf(
                file_path,
                self.model_list,
                batch_multiplier=self.batch_multiplier,
                max_pages=self.max_pages,
                start_page=self.start_page,
            )

            # Log metadata for debugging
            logger.debug(f"PDF metadata: {out_meta}")
            logger.debug(f"Number of images extracted: {len(images)}")

            # Add metadata header to the text
            header_parts = ["# Document Content\n"]

            if out_meta.get("title"):
                header_parts.append(f"**Title:** {out_meta['title']}\n")
            if out_meta.get("author"):
                header_parts.append(f"**Author:** {out_meta['author']}\n")
            if out_meta.get("pages"):
                header_parts.append(f"**Pages:** {out_meta['pages']}\n")

            header_parts.append("---\n\n")

            full_content = "".join(header_parts) + full_text

            logger.info(
                f"Successfully converted PDF to Markdown: {len(full_content)} chars"
            )

            return full_content

        except Exception as e:
            logger.error(f"Marker conversion failed: {e}")
            raise

    def _load_with_pymupdf(self, file_path: str) -> str:
        """
        Fallback: Load PDF using PyMuPDF for standard text extraction.

        Args:
            file_path: Path to the PDF file

        Returns:
            Plain text content
        """
        logger.info(f"Using fallback PyMuPDF loader: {file_path}")

        try:
            doc = fitz.open(file_path)
            text_parts = []

            # Extract metadata
            metadata = doc.metadata
            text_parts.append("# Document Content\n")

            if metadata.get("title"):
                text_parts.append(f"**Title:** {metadata['title']}\n")
            if metadata.get("author"):
                text_parts.append(f"**Author:** {metadata['author']}\n")

            text_parts.append(f"**Pages:** {len(doc)}\n")
            text_parts.append("---\n\n")

            # Extract text from each page
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()

                if text.strip():
                    text_parts.append(f"\n## Page {page_num + 1}\n\n")
                    text_parts.append(text)

            doc.close()

            full_content = "".join(text_parts)

            logger.info(f"Extracted {len(full_content)} chars using PyMuPDF")

            return full_content

        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise
