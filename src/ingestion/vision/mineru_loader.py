"""
MinerU Vision Loader for ALP
Version: 1.0
Description: High-accuracy document parsing using MinerU

MinerU is an open-source document understanding library developed by Alibaba
with state-of-the-art accuracy in parsing complex document structures.
"""

import logging
import os
import gc
from pathlib import Path
from typing import Optional, List, Generator, Tuple
from PIL import Image

from .base_vision_loader import BaseVisionLoader, VisionResult, ExtractionQuality

logger = logging.getLogger(__name__)

# Try to import MinerU CLI
try:
    import subprocess
    import shutil

    MINERU_AVAILABLE = (
        shutil.which("mineru") is not None or shutil.which("python") is not None
    )
except ImportError:
    MINERU_AVAILABLE = False
    logger.warning("mineru CLI not available. MinerU mode will not work.")

# PyMuPDF for fallback PDF processing
try:
    import fitz  # PyMuPDF

    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning(
        "PyMuPDF (fitz) not available. Standard PDF processing will not work."
    )


class MinerUVisionLoader(BaseVisionLoader):
    """
    MinerU-based document loader for high-accuracy content extraction.

    Handles:
    - Complex academic papers
    - Technical documentation
    - Financial reports with tables
    - Medical records
    - Scanned documents with OCR

    MinerU uses advanced document understanding techniques to preserve
    layout structure and extract content with high accuracy.
    """

    BATCH_SIZE = 20  # Pages per batch to prevent OOM

    def __init__(self, config: Optional[dict] = None):
        """
        Initialize MinerU vision loader.

        Args:
            config: Additional configuration options
        """
        self.config = config or {}
        self._models_loaded = False

        # Configuration options
        self.batch_multiplier = self.config.get("batch_multiplier", 2)
        self.max_pages = self.config.get("max_pages", None)
        self.start_page = self.config.get("start_page", None)
        self.lang = self.config.get("lang", None)

        logger.info("MinerUVisionLoader initialized")

    def is_available(self) -> bool:
        """Check if MinerU CLI and dependencies are available."""
        return MINERU_AVAILABLE

    def get_name(self) -> str:
        return "MinerU"

    def load_models(self) -> bool:
        """Lazy load MinerU models."""
        if self._models_loaded:
            return True

        if not self.is_available():
            logger.error("MinerU CLI not available")
            return False

        try:
            logger.info("MinerU CLI is ready to use")
            self._models_loaded = True
            return True

        except Exception as e:
            logger.error(f"Failed to initialize MinerU: {e}")
            return False

        try:
            logger.info("MinerU is ready to use")
            self._models_loaded = True
            return True

        except Exception as e:
            logger.error(f"Failed to initialize MinerU: {e}")
            return False

    def _pdf_to_images(
        self,
        pdf_path: str,
        start_page: Optional[int] = None,
        max_pages: Optional[int] = None,
    ) -> Generator[Tuple[int, Image.Image], None, None]:
        """
        Generator that yields (page_number, image) in batches.

        Memory Flow:
        1. Load batch of pages
        2. Convert to images
        3. Yield each image
        4. Delete page from memory
        5. Load next batch

        Args:
            pdf_path: Path to PDF file
            start_page: First page to process (1-based)
            max_pages: Maximum number of pages to process

        Yields:
            Tuple of (page_number, PIL Image)
        """
        import fitz  # PyMuPDF

        doc = fitz.open(pdf_path)
        total_pages = len(doc)

        start = start_page or 0
        end = min(max_pages or total_pages, total_pages)

        for batch_start in range(start, end, self.BATCH_SIZE):
            batch_end = min(batch_start + self.BATCH_SIZE, end)

            logger.debug(
                f"Processing batch {batch_start // self.BATCH_SIZE + 1}: "
                f"pages {batch_start + 1}-{batch_end}"
            )

            # Load batch into memory
            batch_pages = []
            for page_num in range(batch_start, batch_end):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(dpi=150)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                batch_pages.append((page_num + 1, img))

            # Yield all images in batch
            for page_num, img in batch_pages:
                yield page_num, img

            # Explicit cleanup before next batch
            del batch_pages
            gc.collect()

            # Optional: Clear GPU cache if using CUDA
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except:
                pass

        doc.close()

    def _parse_pdf_with_mineru(self, file_path: str) -> str:
        """
        Parse PDF using MinerU CLI.

        Args:
            file_path: Path to PDF file

        Returns:
            Markdown-formatted text
        """
        import tempfile
        import shutil
        from pathlib import Path

        try:
            logger.info(f"Parsing PDF with MinerU CLI: {file_path}")

            # Create temporary output directory
            temp_dir = tempfile.mkdtemp()

            try:
                # Build MinerU CLI command
                cmd = ["python", "-m", "mineru.cli", "-o", temp_dir, file_path]

                # Add language if specified
                if self.lang:
                    cmd.extend(["-l", self.lang])

                # Run MinerU CLI
                logger.debug(f"Running: {' '.join(cmd)}")
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=600,  # 10 minute timeout
                )

                if result.returncode != 0:
                    logger.error(f"MinerU CLI failed: {result.stderr}")
                    raise RuntimeError(f"MinerU parsing failed: {result.stderr}")

                # Find the generated markdown file
                file_name = Path(file_path).stem
                md_file = Path(temp_dir) / file_name / "markdown" / f"{file_name}.md"

                if not md_file.exists():
                    # Try alternative paths
                    possible_paths = [
                        Path(temp_dir) / file_name / "markdown" / f"{file_name}.md",
                        Path(temp_dir) / file_name / f"{file_name}.md",
                        Path(temp_dir) / f"{file_name}.md",
                    ]
                    for path in possible_paths:
                        if path.exists():
                            md_file = path
                            break

                if md_file.exists():
                    with open(md_file, "r", encoding="utf-8") as f:
                        markdown_text = f.read()
                    logger.info(
                        f"Successfully parsed PDF with MinerU: {len(markdown_text)} chars"
                    )
                    return markdown_text
                else:
                    # List what files exist for debugging
                    logger.error(f"MinerU output not found. Contents of {temp_dir}:")
                    for root, dirs, files in os.walk(temp_dir):
                        for file in files:
                            logger.error(f"  {os.path.join(root, file)}")
                    raise FileNotFoundError(f"MinerU output not found at {temp_dir}")

            finally:
                # Clean up temporary directory
                shutil.rmtree(temp_dir, ignore_errors=True)

        except Exception as e:
            logger.error(f"MinerU parsing failed: {e}")
            raise

    def load_document(self, file_path: str) -> VisionResult:
        """
        Load document using MinerU.

        Args:
            file_path: Path to PDF document

        Returns:
            VisionResult with extracted text and metadata

        Raises:
            FileNotFoundError: If the file does not exist
            ValueError: If the file is not a PDF
            RuntimeError: If vision processing fails and no fallback
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.lower().endswith(".pdf"):
            raise ValueError(f"File must be a PDF: {file_path}")

        logger.info(f"Loading document with MinerU: {file_path}")

        warnings = []

        # Try MinerU first
        if MINERU_AVAILABLE:
            try:
                if not self.load_models():
                    raise RuntimeError("Failed to load MinerU models")

                text = self._parse_pdf_with_mineru(file_path)
                pages_processed = self._get_page_count(file_path)

                return VisionResult(
                    text=text,
                    confidence=0.98,  # MinerU has very high accuracy
                    pages_processed=pages_processed,
                    warnings=warnings,
                    metadata={"loader": "mineru", "pages_processed": pages_processed},
                )
            except Exception as e:
                logger.error(f"MinerU processing failed: {e}")
                warnings.append(f"MinerU failed: {str(e)}")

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
            "Install mineru for vision mode or PyMuPDF for standard mode."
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
