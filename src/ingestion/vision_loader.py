"""
Vision Loader Module for ALP - "The Eyes" Upgrade
Version: 1.0
Description: Layout-preserving PDF to Markdown conversion using marker
Handles complex documents with tables, charts, and multi-column layouts
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import logging
import os
from typing import Any, Dict, Optional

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


class VisionPDFLoader:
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
        Initialize the Vision PDF Loader.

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

        logger.info("VisionPDFLoader initialized")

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

    def load_document(self, file_path: str, force_vision: bool = False) -> str:
        """
        Load a PDF document with layout preservation.

        Args:
            file_path: Path to the PDF file
            force_vision: If True, only use vision mode; if False, fall back
                         to standard processing on error

        Returns:
            Markdown-formatted text of the document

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

        logger.info(f"Loading document with vision mode: {file_path}")

        # Try vision mode first
        if MARKER_AVAILABLE:
            try:
                return self._load_with_marker(file_path)
            except Exception as e:
                logger.error(f"Vision mode failed: {e}")
                if force_vision:
                    raise RuntimeError(f"Vision processing failed: {e}") from e
                logger.info("Falling back to standard PDF processing")

        # Fallback to standard PyMuPDF
        if PYMUPDF_AVAILABLE and not force_vision:
            return self._load_with_pymupdf(file_path)

        raise RuntimeError(
            "No PDF loader available. "
            "Install marker-pdf for vision mode or PyMuPDF for standard mode."
        )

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

    def is_available(self) -> bool:
        """
        Check if vision mode is available.

        Returns:
            True if marker-pdf is installed and models can be loaded
        """
        return MARKER_AVAILABLE and self._load_models()


def create_vision_loader(config: Optional[Dict[str, Any]] = None) -> VisionPDFLoader:
    """
    Factory function to create a VisionPDFLoader instance.

    Args:
        config: Configuration dictionary

    Returns:
        VisionPDFLoader instance
    """
    return VisionPDFLoader(config)
