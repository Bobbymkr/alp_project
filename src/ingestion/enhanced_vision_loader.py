"""
Enhanced Vision Loader Module for ALP - "The Eyes" Upgrade v2.0
Version: 2.0
Description: Layout-preserving PDF to Markdown with smart enhancements
Enhancements: Table parsing, smart chunking, figure descriptions, quality metrics, post-processing
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import logging
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import hashlib

logger = logging.getLogger(__name__)

# Try to import marker for layout-preserving PDF conversion
try:
    from marker.convert import convert_single_pdf
    from marker.models import load_all_models

    MARKER_AVAILABLE = True
except ImportError:
    MARKER_AVAILABLE = False
    logger.warning("marker-pdf not available. Vision mode will not work.")

# PyMuPDF for fallback PDF processing and image extraction
try:
    import fitz  # PyMuPDF

    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning(
        "PyMuPDF (fitz) not available. Standard PDF processing will not work."
    )

# Optional: PIL for image processing
try:
    from PIL import Image
    import io

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Optional: Transformers for figure description
try:
    from transformers import pipeline
    from transformers import AutoProcessor, AutoModelForVision2Seq

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False


@dataclass
class TableData:
    """Structured table data extracted from document."""

    headers: List[str]
    rows: List[List[str]]
    caption: Optional[str] = None
    page: int = 0

    def to_text(self) -> str:
        """Convert table to readable text format."""
        lines = []
        if self.caption:
            lines.append(f"Table: {self.caption}")
        lines.append(" | ".join(self.headers))
        lines.append("-" * len(lines[-1]))
        for row in self.rows:
            lines.append(" | ".join(row))
        return "\n".join(lines)

    def to_semantic_chunks(self) -> List[str]:
        """Convert table to semantic chunks for RAG."""
        chunks = []
        if self.caption:
            chunks.append(f"Table {self.caption}: " + " | ".join(self.headers))
        else:
            chunks.append("Table with columns: " + " | ".join(self.headers))

        # Each row becomes a semantic chunk
        for row in self.rows:
            row_data = dict(zip(self.headers, row))
            chunk_text = "; ".join([f"{k}: {v}" for k, v in row_data.items()])
            chunks.append(chunk_text)

        return chunks


@dataclass
class ExtractionQuality:
    """Quality metrics for document extraction."""

    total_pages: int = 0
    pages_with_content: int = 0
    tables_found: int = 0
    images_found: int = 0
    tables_parsed: int = 0
    images_described: int = 0
    confidence_score: float = 0.0
    warnings: List[str] = field(default_factory=list)

    def calculate_confidence(self) -> float:
        """Calculate overall confidence score."""
        if self.total_pages == 0:
            return 0.0

        coverage = self.pages_with_content / self.total_pages
        table_success = (
            self.tables_parsed / self.tables_found if self.tables_found > 0 else 1.0
        )
        image_success = (
            self.images_described / self.images_found if self.images_found > 0 else 1.0
        )

        # Weighted average
        self.confidence_score = (
            (coverage * 0.5) + (table_success * 0.3) + (image_success * 0.2)
        )
        return self.confidence_score


class EnhancedVisionPDFLoader:
    """
    Enhanced vision-based PDF loader with smart document understanding.

    New capabilities:
    1. Structured table extraction with semantic chunking
    2. Figure/chart descriptions using local vision models
    3. Smart chunking preserving document structure
    4. Quality metrics and confidence scoring
    5. Post-processing for cleaner output
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Enhanced Vision PDF Loader.

        Args:
            config: Configuration dictionary with vision settings
        """
        self.config = config or {}
        self.model_list = None
        self._models_loaded = False
        self._vision_model = None
        self._vision_processor = None

        # Configuration options
        self.batch_multiplier = self.config.get("batch_multiplier", 2)
        self.max_pages = self.config.get("max_pages", None)
        self.start_page = self.config.get("start_page", None)
        self.lang = self.config.get("lang", None)

        # Enhancement options
        self.enable_table_parsing = self.config.get("enable_table_parsing", True)
        self.enable_figure_descriptions = self.config.get(
            "enable_figure_descriptions", False
        )
        self.enable_smart_chunking = self.config.get("enable_smart_chunking", True)
        self.enable_quality_metrics = self.config.get("enable_quality_metrics", True)
        self.vision_model_name = self.config.get(
            "vision_model", "microsoft/git-base-coco"
        )

        self.last_quality_metrics: Optional[ExtractionQuality] = None
        self.last_tables: List[TableData] = []

        logger.info(
            f"EnhancedVisionPDFLoader initialized (tables={self.enable_table_parsing}, "
            f"figures={self.enable_figure_descriptions})"
        )

    def _load_models(self) -> bool:
        """Load marker models on first use (lazy loading)."""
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

    def _load_vision_model(self) -> bool:
        """Load vision model for figure descriptions (lazy loading)."""
        if self._vision_model is not None:
            return True

        if not TRANSFORMERS_AVAILABLE:
            logger.warning("Transformers not available for figure descriptions")
            return False

        if not PIL_AVAILABLE:
            logger.warning("PIL not available for figure descriptions")
            return False

        try:
            logger.info(f"Loading vision model: {self.vision_model_name}")
            self._vision_processor = AutoProcessor.from_pretrained(
                self.vision_model_name
            )
            self._vision_model = AutoModelForVision2Seq.from_pretrained(
                self.vision_model_name
            )
            logger.info("Vision model loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to load vision model: {e}")
            return False

    def load_document(
        self, file_path: str, force_vision: bool = False
    ) -> Tuple[str, ExtractionQuality]:
        """
        Load a PDF document with layout preservation and enhancements.

        Args:
            file_path: Path to the PDF file
            force_vision: If True, only use vision mode; if False, fall back

        Returns:
            Tuple of (markdown_text, quality_metrics)
        """
        # Validate input
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        if not file_path.lower().endswith(".pdf"):
            raise ValueError(f"File must be a PDF: {file_path}")

        logger.info(f"Loading document with enhanced vision mode: {file_path}")

        # Initialize quality metrics
        quality = ExtractionQuality()

        # Try vision mode first
        if MARKER_AVAILABLE:
            try:
                result = self._load_with_marker(file_path, quality)
                self.last_quality_metrics = quality
                return result, quality
            except Exception as e:
                logger.error(f"Vision mode failed: {e}")
                quality.warnings.append(f"Vision mode failed: {str(e)}")
                if force_vision:
                    raise RuntimeError(f"Vision processing failed: {e}") from e
                logger.info("Falling back to standard PDF processing")

        # Fallback to standard PyMuPDF
        if PYMUPDF_AVAILABLE and not force_vision:
            result = self._load_with_pymupdf(file_path, quality)
            self.last_quality_metrics = quality
            return result, quality

        raise RuntimeError(
            "No PDF loader available. "
            "Install marker-pdf for vision mode or PyMuPDF for standard mode."
        )

    def _load_with_marker(self, file_path: str, quality: ExtractionQuality) -> str:
        """
        Load PDF using marker with enhancements.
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

            # Update quality metrics
            quality.total_pages = out_meta.get("pages", 0)
            quality.images_found = len(images)

            # Log metadata
            logger.debug(f"PDF metadata: {out_meta}")

            # Add metadata header
            header_parts = ["# Document Content\n"]

            if out_meta.get("title"):
                header_parts.append(f"**Title:** {out_meta['title']}\n")
            if out_meta.get("author"):
                header_parts.append(f"**Author:** {out_meta['author']}\n")

            header_parts.append(f"**Pages:** {quality.total_pages}\n")
            header_parts.append("---\n\n")

            # Process enhancements
            processed_text = full_text

            # 1. Parse tables if enabled
            if self.enable_table_parsing:
                processed_text, tables = self._extract_tables(processed_text)
                quality.tables_found = len(tables)
                quality.tables_parsed = len(tables)
                self.last_tables = tables
                logger.info(f"Extracted {len(tables)} tables from document")

            # 2. Describe figures if enabled
            if self.enable_figure_descriptions and images:
                figure_descriptions = self._describe_figures(images)
                quality.images_described = len(figure_descriptions)
                processed_text = self._insert_figure_descriptions(
                    processed_text, figure_descriptions
                )

            # 3. Post-process text
            processed_text = self._post_process_text(processed_text)

            # Count pages with content
            quality.pages_with_content = len(
                [p for p in processed_text.split("## Page") if p.strip()]
            )

            # Calculate confidence
            quality.calculate_confidence()

            full_content = "".join(header_parts) + processed_text

            logger.info(
                f"Successfully converted PDF: {len(full_content)} chars, "
                f"confidence={quality.confidence_score:.2%}"
            )

            return full_content

        except Exception as e:
            logger.error(f"Marker conversion failed: {e}")
            raise

    def _extract_tables(self, text: str) -> Tuple[str, List[TableData]]:
        """
        Extract and parse markdown tables from text.

        Returns:
            Tuple of (text_with_table_markers, list_of_table_data)
        """
        tables = []

        # Pattern to match markdown tables
        table_pattern = r"(\|[^\n]+\|\n\|[-\s|:]+\|\n(?:\|[^\n]+\|\n?)+)"

        def replace_table(match):
            table_text = match.group(1)
            lines = table_text.strip().split("\n")

            if len(lines) < 2:
                return table_text

            # Parse headers
            headers = [cell.strip() for cell in lines[0].split("|") if cell.strip()]

            # Skip separator line
            rows = []
            for line in lines[2:]:
                if line.strip():
                    row = [cell.strip() for cell in line.split("|") if cell.strip()]
                    if row:
                        rows.append(row)

            # Create table data
            table_data = TableData(headers=headers, rows=rows)
            tables.append(table_data)

            # Replace with enriched version
            return f"\n[TABLE {len(tables)}]\n{table_text}\n[/TABLE]\n"

        processed_text = re.sub(table_pattern, replace_table, text)

        return processed_text, tables

    def _describe_figures(self, images: List[Any]) -> List[Dict[str, Any]]:
        """
        Generate descriptions for figures/images in the document.
        """
        descriptions = []

        if not self._load_vision_model():
            return descriptions

        logger.info(f"Describing {len(images)} figures...")

        for idx, img_data in enumerate(images):
            try:
                # Convert image data to PIL Image
                if isinstance(img_data, bytes):
                    img = Image.open(io.BytesIO(img_data))
                elif isinstance(img_data, Image.Image):
                    img = img_data
                else:
                    continue

                # Generate description using vision model
                inputs = self._vision_processor(images=img, return_tensors="pt")
                generated_ids = self._vision_model.generate(**inputs, max_length=50)
                description = self._vision_processor.batch_decode(
                    generated_ids, skip_special_tokens=True
                )[0]

                descriptions.append(
                    {
                        "index": idx,
                        "description": description,
                        "type": "figure",
                    }
                )

                logger.debug(f"Figure {idx}: {description}")

            except Exception as e:
                logger.warning(f"Failed to describe figure {idx}: {e}")

        return descriptions

    def _insert_figure_descriptions(
        self, text: str, descriptions: List[Dict[str, Any]]
    ) -> str:
        """
        Insert figure descriptions into the text.
        """
        # Simple strategy: append figure descriptions at the end of sections
        if not descriptions:
            return text

        figure_section = "\n\n## Figures and Charts\n\n"
        for desc in descriptions:
            figure_section += (
                f"**Figure {desc['index'] + 1}:** {desc['description']}\n\n"
            )

        return text + figure_section

    def _post_process_text(self, text: str) -> str:
        """
        Clean and normalize the extracted text.
        """
        # Remove excessive whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Normalize bullet points
        text = re.sub(r"^[\s]*[\*\-\+][\s]*", "- ", text, flags=re.MULTILINE)

        # Fix broken sentences (lines that end without punctuation and next line starts lowercase)
        text = re.sub(r"([a-zA-Z])\n([a-z])", r"\1 \2", text)

        # Remove page break artifacts
        text = re.sub(r"\n?Page \d+ of \d+\n?", "\n", text, flags=re.IGNORECASE)

        return text.strip()

    def _load_with_pymupdf(self, file_path: str, quality: ExtractionQuality) -> str:
        """
        Fallback: Load PDF using PyMuPDF with basic enhancements.
        """
        logger.info(f"Using fallback PyMuPDF loader: {file_path}")

        try:
            doc = fitz.open(file_path)
            text_parts = []

            quality.total_pages = len(doc)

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
                    quality.pages_with_content += 1
                    text_parts.append(f"\n## Page {page_num + 1}\n\n")
                    text_parts.append(text)

                # Count images
                image_list = page.get_images()
                quality.images_found += len(image_list)

            doc.close()

            full_content = "".join(text_parts)

            # Post-process
            full_content = self._post_process_text(full_content)

            quality.calculate_confidence()

            logger.info(
                f"Extracted {len(full_content)} chars using PyMuPDF "
                f"(confidence={quality.confidence_score:.2%})"
            )

            return full_content

        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise

    def get_semantic_chunks(
        self, text: str, chunk_size: int = 1000, chunk_overlap: int = 200
    ) -> List[str]:
        """
        Create semantic chunks preserving document structure.

        Unlike standard chunking, this:
        - Keeps tables intact
        - Preserves section boundaries
        - Maintains context around headings
        """
        if not self.enable_smart_chunking:
            # Return standard chunks
            return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]

        chunks = []

        # Split by major sections (## headers)
        sections = re.split(r"\n(?=## )", text)

        current_chunk = ""
        for section in sections:
            section = section.strip()
            if not section:
                continue

            # If adding this section would exceed chunk size, save current chunk
            if len(current_chunk) + len(section) > chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                # Keep overlap from previous chunk
                overlap_text = (
                    current_chunk[-chunk_overlap:] if chunk_overlap > 0 else ""
                )
                current_chunk = overlap_text + "\n\n" + section
            else:
                if current_chunk:
                    current_chunk += "\n\n"
                current_chunk += section

        # Don't forget the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())

        # Add table semantic chunks if available
        if self.last_tables:
            for table in self.last_tables:
                table_chunks = table.to_semantic_chunks()
                chunks.extend(table_chunks)

        logger.info(f"Created {len(chunks)} semantic chunks")
        return chunks

    def is_available(self) -> bool:
        """Check if vision mode is available."""
        return MARKER_AVAILABLE and self._load_models()

    def get_last_quality_metrics(self) -> Optional[ExtractionQuality]:
        """Get quality metrics from last document processing."""
        return self.last_quality_metrics

    def get_last_tables(self) -> List[TableData]:
        """Get tables extracted from last document."""
        return self.last_tables


def create_enhanced_vision_loader(
    config: Optional[Dict[str, Any]] = None,
) -> EnhancedVisionPDFLoader:
    """
    Factory function to create an EnhancedVisionPDFLoader instance.

    Args:
        config: Configuration dictionary

    Returns:
        EnhancedVisionPDFLoader instance
    """
    return EnhancedVisionPDFLoader(config)
