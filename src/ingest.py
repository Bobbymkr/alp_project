"""
PDF Ingestion Module for ALP
Version: 1.0 (Refactored)
Description: Handles PDF processing, text chunking, embedding generation, and vector storage
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code

ARCHITECTURE NOTE (Phase 1 Refactoring):
This module now serves as a compatibility wrapper. The core logic has been extracted
into separate modules under src/ingestion/:
- src.ingestion.pdf_processor: PDF text extraction
- src.ingestion.text_chunker: Text splitting
- src.ingestion.embedding_generator: Vector generation
- src.ingestion.chromadb_manager: Vector storage

This module re-exports these classes for backward compatibility.
"""

import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

# Re-export availability flags from extracted modules
try:
    from src.ingestion.pdf_processor import PYMUPDF_AVAILABLE
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    from src.ingestion.text_chunker import LANGCHAIN_AVAILABLE, Document
except ImportError:
    LANGCHAIN_AVAILABLE = False

    class Document:
        def __init__(self, page_content: str, metadata: Dict[str, Any] = None):
            self.page_content = page_content
            self.metadata = metadata or {}


try:
    from src.ingestion.embedding_generator import (
        SENTENCE_TRANSFORMERS_AVAILABLE,
        TQDM_AVAILABLE,
    )
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    TQDM_AVAILABLE = False

try:
    from src.ingestion.chromadb_manager import CHROMADB_AVAILABLE
except ImportError:
    CHROMADB_AVAILABLE = False

# Import extracted modules
from src.ingestion.pdf_processor import PDFProcessor, create_pdf_processor
from src.ingestion.text_chunker import TextChunker, create_text_chunker
from src.ingestion.text_chunker import RecursiveCharacterTextSplitter
from src.ingestion.embedding_generator import (
    EmbeddingGenerator,
    create_embedding_generator,
    SentenceTransformer,
)
from src.ingestion.chromadb_manager import ChromaDBManager, create_chromadb_manager

# Import existing utilities (following plan V2)
from src.utils import (
    add_processing_record,
    calculate_file_hash,
    format_timestamp,
    get_file_size_mb,
    log_failed_file,
    sanitize_filename,
    validate_pdf_file,
)

# Import CLARA fallback manager
try:
    from src.clara_fallback import CLARAFallbackManager

    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False
    logging.warning("CLARA fallback manager not available")

# Audit module for consistency checking (Week 5)
try:
    from src.audit import verify_document as audit_verify_document

    AUDIT_AVAILABLE = True
except ImportError:
    AUDIT_AVAILABLE = False
    logging.warning("Audit module not available. Consistency checks will be skipped.")

# Transformers for CLARA compression
try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available. CLARA compression will not work.")

# Vision and Audio loaders - "The Eyes and Ears" Upgrade
try:
    from src.ingestion.vision_loader import VisionPDFLoader, create_vision_loader

    VISION_LOADER_AVAILABLE = True
except ImportError:
    VISION_LOADER_AVAILABLE = False
    logging.warning(
        "Vision loader not available. "
        "Install marker-pdf for layout-preserving PDF conversion."
    )

try:
    from src.ingestion.audio_loader import AudioVideoLoader, create_audio_loader

    AUDIO_LOADER_AVAILABLE = True
except ImportError:
    AUDIO_LOADER_AVAILABLE = False
    logging.warning(
        "Audio loader not available. "
        "Install yt-dlp and openai-whisper for audio/video processing."
    )


@dataclass
class ProcessingResult:
    """
    Result of processing a single file.

    Attributes:
        success: Whether processing succeeded
        file_path: Path to the processed file
        chunks_created: Number of chunks created (0 if failed)
        error_message: Error message if failed, None if successful
        processing_time: Time taken to process in seconds
    """

    success: bool
    file_path: str
    chunks_created: int = 0
    error_message: Optional[str] = None
    processing_time: float = 0.0


@dataclass
class IngestionReport:
    """
    Report of directory processing operation.

    Attributes:
        success_count: Number of successfully processed files
        failure_count: Number of failed files
        total_files: Total number of files processed
        total_chunks: Total number of chunks created
        processing_time: Total processing time in seconds
    """

    success_count: int = 0
    failure_count: int = 0
    total_files: int = 0
    total_chunks: int = 0
    processing_time: float = 0.0


class UniversalLoader:
    """
    Universal document and media loader - "The Eyes and Ears" Upgrade.

    Auto-detects input type and routes to appropriate specialized loader:
    - PDF files: Uses VisionPDFLoader (layout-preserving) or PDFProcessor (standard)
    - YouTube URLs: Downloads audio and transcribes with Whisper
    - Audio files: Transcribes with Whisper
    - Video files: Extracts audio and transcribes with Whisper

    This class provides a single interface for all ingestion sources,
    creating the "Jarvis" experience where the system figures out
    what type of content it's receiving.

    Example:
        >>> loader = UniversalLoader(config, logger)
        >>> result = loader.load("https://youtube.com/watch?v=...")
        >>> result = loader.load("document.pdf", use_vision=True)
        >>> result = loader.load("lecture.mp3")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize the Universal Loader.

        Args:
            config: Configuration dictionary with vision and audio settings
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger

        # Initialize specialized loaders (lazy loading - models load on first use)
        self.vision_loader = None
        self.audio_loader = None
        self.pdf_processor = None

        # Configuration
        self.vision_config = config.get("universal_ingestion", {}).get("vision", {})
        self.audio_config = config.get("universal_ingestion", {}).get("audio", {})
        self.universal_enabled = config.get("features", {}).get(
            "universal_ingestion", True
        )

        self.logger.info("UniversalLoader initialized")

    def load(self, source: str, use_vision: bool = False, **kwargs) -> Optional[str]:
        """
        Load content from any source (URL, file path).

        Auto-detects the source type and routes to the appropriate loader.

        Args:
            source: URL (YouTube, direct) or file path
            use_vision: If True, use layout-preserving PDF processing
            **kwargs: Additional arguments passed to specific loaders

        Returns:
            Text content of the source, or None on error

        Raises:
            ValueError: If source type cannot be determined
            RuntimeError: If no suitable loader is available
        """
        if not self.universal_enabled:
            self.logger.warning("Universal ingestion is disabled in config")
            return None

        self.logger.info(f"UniversalLoader processing: {source}")

        # Detect source type
        source_type = self._detect_source_type(source)
        self.logger.debug(f"Detected source type: {source_type}")

        # Route to appropriate loader
        if source_type == "youtube":
            return self._load_audio_video(source, **kwargs)

        elif source_type == "audio":
            return self._load_audio_video(source, **kwargs)

        elif source_type == "video":
            return self._load_audio_video(source, **kwargs)

        elif source_type == "pdf":
            return self._load_pdf(source, use_vision=use_vision, **kwargs)

        else:
            error_msg = f"Unsupported source type: {source_type}"
            self.logger.error(error_msg)
            raise ValueError(error_msg)

    def _detect_source_type(self, source: str) -> str:
        """
        Detect the type of source from string patterns.

        Args:
            source: URL or file path

        Returns:
            Source type identifier
        """
        from urllib.parse import urlparse

        # Check if it's a URL
        parsed = urlparse(source)
        is_url = bool(parsed.scheme and parsed.netloc)

        if is_url:
            # Check for YouTube
            youtube_patterns = [
                r"youtube\.com/watch\?",
                r"youtu\.be/",
                r"youtube\.com/shorts/",
                r"youtube\.com/embed/",
            ]
            import re

            for pattern in youtube_patterns:
                if re.search(pattern, source):
                    return "youtube"

            # Direct audio/video URLs
            lower_url = source.lower()
            if any(ext in lower_url for ext in [".mp3", ".wav", ".m4a", ".flac"]):
                return "audio"
            if any(ext in lower_url for ext in [".mp4", ".avi", ".mkv", ".mov"]):
                return "video"

            # Assume it's a direct media URL
            return "audio"  # Default to audio for unknown URLs

        # Check file extension for local files
        if os.path.exists(source):
            ext = os.path.splitext(source)[1].lower()

            if ext == ".pdf":
                return "pdf"

            audio_exts = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"}
            if ext in audio_exts:
                return "audio"

            video_exts = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv"}
            if ext in video_exts:
                return "video"

        # If it looks like a URL but file doesn't exist
        if source.startswith(("http://", "https://")):
            return "audio"  # Assume audio URL

        raise ValueError(f"Cannot determine source type for: {source}")

    def _load_pdf(
        self, file_path: str, use_vision: bool = False, **kwargs
    ) -> Optional[str]:
        """
        Load PDF file using appropriate loader.

        Args:
            file_path: Path to PDF file
            use_vision: If True, use layout-preserving vision loader
            **kwargs: Additional arguments

        Returns:
            Text content of the PDF
        """
        if use_vision and VISION_LOADER_AVAILABLE:
            return self._load_with_vision(file_path, **kwargs)
        else:
            return self._load_with_standard_pdf(file_path, **kwargs)

    def _load_with_vision(self, file_path: str, **kwargs) -> Optional[str]:
        """
        Load PDF using VisionPDFLoader for layout preservation.

        Args:
            file_path: Path to PDF file
            **kwargs: Additional arguments

        Returns:
            Markdown-formatted text content
        """
        if not VISION_LOADER_AVAILABLE:
            self.logger.warning("Vision loader not available, falling back to standard")
            return self._load_with_standard_pdf(file_path, **kwargs)

        try:
            if self.vision_loader is None:
                self.vision_loader = create_vision_loader(self.vision_config)

            self.logger.info(f"Loading PDF with vision mode: {file_path}")
            text = self.vision_loader.load_document(file_path)
            self.logger.info(f"Vision mode extracted {len(text) if text else 0} chars")
            return text

        except Exception as e:
            self.logger.error(f"Vision mode failed: {e}")
            # Fall back to standard processing
            force_vision = self.vision_config.get("force_vision_mode", False)
            if not force_vision:
                self.logger.info("Falling back to standard PDF processing")
                return self._load_with_standard_pdf(file_path, **kwargs)
            return None

    def _load_with_standard_pdf(self, file_path: str, **kwargs) -> Optional[str]:
        """
        Load PDF using standard PDFProcessor.

        Args:
            file_path: Path to PDF file
            **kwargs: Additional arguments

        Returns:
            Plain text content
        """
        try:
            if self.pdf_processor is None:
                self.pdf_processor = PDFProcessor(self.config, self.logger)

            self.logger.info(f"Loading PDF with standard mode: {file_path}")
            page_data = self.pdf_processor.extract_text(file_path)

            if page_data:
                # Convert page tuples to single text
                text_parts = []
                for page_text, page_num in page_data:
                    text_parts.append(f"\n## Page {page_num}\n\n")
                    text_parts.append(page_text)

                full_text = "".join(text_parts)
                self.logger.info(f"Standard mode extracted {len(full_text)} chars")
                return full_text

            return None

        except Exception as e:
            self.logger.error(f"Standard PDF processing failed: {e}")
            return None

    def _load_audio_video(self, source: str, **kwargs) -> Optional[str]:
        """
        Load and transcribe audio/video source.

        Args:
            source: URL or file path to audio/video
            **kwargs: Additional arguments

        Returns:
            Transcribed text content
        """
        if not AUDIO_LOADER_AVAILABLE:
            error_msg = "Audio loader not available. Install yt-dlp and openai-whisper."
            self.logger.error(error_msg)
            raise RuntimeError(error_msg)

        try:
            if self.audio_loader is None:
                self.audio_loader = create_audio_loader(self.audio_config)

            self.logger.info(f"Transcribing audio/video: {source}")
            result = self.audio_loader.process(source)

            if result and "text" in result:
                text = result["text"]
                self.logger.info(
                    f"Transcription complete: {len(text)} chars, "
                    f"language: {result.get('language', 'unknown')}"
                )
                return text

            return None

        except Exception as e:
            self.logger.error(f"Audio/video processing failed: {e}")
            return None

    def is_source_supported(self, source: str) -> bool:
        """
        Check if a source is supported by the universal loader.

        Args:
            source: URL or file path to check

        Returns:
            True if the source can be processed
        """
        try:
            source_type = self._detect_source_type(source)

            if source_type == "youtube":
                return AUDIO_LOADER_AVAILABLE

            if source_type in ["audio", "video"]:
                return AUDIO_LOADER_AVAILABLE

            if source_type == "pdf":
                return VISION_LOADER_AVAILABLE or PYMUPDF_AVAILABLE

            return False

        except ValueError:
            return False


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


class TextChunker:
    """
    Breaks long text into smaller, manageable pieces (chunks).

    Why do we need this? AI models can only process limited amounts of text
    at once. A 300-page book is too large, so we split it into smaller chunks
    (like paragraphs or sections) that the AI can handle.

    The chunker is smart:
    - It tries to split at natural boundaries (paragraphs, sentences)
    - It keeps related information together
    - Each chunk is about 500 characters (roughly 1-2 paragraphs)
    - Chunks overlap slightly to maintain context

    IMPORTANT: chunk_size is in CHARACTERS, not words or tokens.
    - 500 characters ≈ 125 tokens ≈ 1-2 paragraphs

    Responsibilities:
    - Split text into optimal-sized chunks
    - Preserve meaning (don't split mid-sentence)
    - Attach metadata (source file, page number) to each chunk
    - Validate chunk quality

    Example:
        >>> chunker = TextChunker(config, logger)
        >>> chunks = chunker.chunk_text(long_text, metadata)
        >>> print(f"Created {len(chunks)} chunks")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize text chunker.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger

        # Load from existing config structure
        text_config = config.get("text_processing", {})
        self.chunk_size = text_config.get("chunk_size", 500)  # characters
        self.chunk_overlap = text_config.get("chunk_overlap", 50)  # characters
        self.separators = text_config.get("separators", ["\n\n", "\n", ". ", " ", ""])
        self.min_chunk_size = text_config.get("min_chunk_size", 100)
        self.max_chunk_size = text_config.get("max_chunk_size", 1000)

        # Initialize LangChain text splitter
        if LANGCHAIN_AVAILABLE:
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                separators=self.separators,
                length_function=len,  # Count characters, not tokens
            )
        else:
            self.text_splitter = None
            self.logger.warning("LangChain not available. Text chunking will not work.")

    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Document]:
        """
        Split text into chunks with metadata.

        Implements fail-soft: returns empty list on error instead of crashing.

        Args:
            text: Text to chunk
            metadata: Metadata to attach to each chunk (source_file, file_hash, etc.)

        Returns:
            List of LangChain Document objects with metadata attached
        """
        if not LANGCHAIN_AVAILABLE:
            error_msg = "LangChain not available. Cannot chunk text."
            self.logger.error(error_msg)
            return []

        if not text or not text.strip():
            self.logger.warning("Empty text provided for chunking")
            return []

        try:
            # Create initial document
            initial_doc = Document(page_content=text, metadata=metadata.copy())

            # Split into chunks using LangChain
            chunks = self.text_splitter.split_documents([initial_doc])

            # Add chunk-specific metadata to each chunk
            for idx, chunk in enumerate(chunks):
                # Add chunk index to metadata
                chunk.metadata["chunk_index"] = idx
                chunk.metadata["total_chunks"] = len(chunks)
                chunk.metadata["chunk_size"] = len(chunk.page_content)

                # Ensure all original metadata is preserved
                for key, value in metadata.items():
                    if key not in chunk.metadata:
                        chunk.metadata[key] = value

            self.logger.info(
                f"Text chunked into {len(chunks)} chunks (chunk_size: {self.chunk_size} chars)"
            )
            return chunks

        except Exception as e:
            error_msg = f"Error chunking text: {str(e)}"
            self.logger.error(error_msg)
            return []

    def validate_chunks(self, chunks: List[Document]) -> bool:
        """
        Validate that chunks meet quality requirements.

        Validates:
        - Chunks are not empty
        - Chunk sizes are within min/max bounds
        - All chunks have required metadata
        - Chunk count is reasonable

        Args:
            chunks: List of Document chunk objects

        Returns:
            True if all chunks are valid, False otherwise
        """
        if not chunks:
            self.logger.warning("No chunks to validate")
            return False

        try:
            valid_count = 0
            invalid_reasons = []

            for idx, chunk in enumerate(chunks):
                # Check chunk is not empty
                if not chunk.page_content or not chunk.page_content.strip():
                    invalid_reasons.append(f"Chunk {idx} is empty")
                    continue

                # Check chunk size
                chunk_size = len(chunk.page_content)
                if chunk_size < self.min_chunk_size:
                    invalid_reasons.append(
                        f"Chunk {idx} too small ({chunk_size} < {self.min_chunk_size})"
                    )
                    continue

                if chunk_size > self.max_chunk_size:
                    invalid_reasons.append(
                        f"Chunk {idx} too large ({chunk_size} > {self.max_chunk_size})"
                    )
                    continue

                # Check required metadata
                required_metadata = ["chunk_index", "total_chunks", "chunk_size"]
                missing_metadata = [
                    key for key in required_metadata if key not in chunk.metadata
                ]
                if missing_metadata:
                    invalid_reasons.append(
                        f"Chunk {idx} missing metadata: {missing_metadata}"
                    )
                    continue

                valid_count += 1

            # Log validation results
            if invalid_reasons:
                self.logger.warning(
                    f"Chunk validation found {len(invalid_reasons)} issues: {invalid_reasons[:5]}"
                )
                if len(invalid_reasons) > 5:
                    self.logger.warning(
                        f"... and {len(invalid_reasons) - 5} more issues"
                    )

            # Consider valid if at least 80% of chunks are valid
            validity_ratio = valid_count / len(chunks) if chunks else 0
            is_valid = validity_ratio >= 0.8

            if is_valid:
                self.logger.debug(
                    f"Chunk validation passed: {valid_count}/{len(chunks)} chunks valid"
                )
            else:
                self.logger.warning(
                    f"Chunk validation failed: {valid_count}/{len(chunks)} chunks valid ({validity_ratio:.1%})"
                )

            return is_valid

        except Exception as e:
            error_msg = f"Error validating chunks: {str(e)}"
            self.logger.error(error_msg)
            return False


class EmbeddingGenerator:
    """
    Converts text chunks into mathematical representations (vectors).

    Why do we need this? Computers can't understand text directly. We need
    to convert text into numbers (vectors) so the computer can:
    - Compare similarity between texts
    - Search for relevant information quickly
    - Store knowledge efficiently

    Think of it like creating a "fingerprint" for each piece of text.
    Similar texts have similar fingerprints.

    Model used: sentence-transformers/all-MiniLM-L6-v2
    - This is different from the chat model (TinyLlama/Llama3)
    - This model is specifically for creating embeddings
    - It's fast and works well for search

    Supports both CPU and GPU:
    - GPU: Fast processing (seconds)
    - CPU: Slower but works on any computer (minutes)

    Responsibilities:
    - Load the embedding model when needed
    - Convert text chunks into vectors (embeddings)
    - Process multiple chunks efficiently (batching)
    - Handle errors gracefully (GPU fallback to CPU)

    Example:
        >>> generator = EmbeddingGenerator(config, logger)
        >>> embeddings = generator.generate_embeddings(chunks)
        >>> print(f"Generated {len(embeddings)} embeddings")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize embedding generator.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self.model = None

        # Load from existing config structure
        model_config = config.get("model", {})
        self.model_name = model_config.get(
            "embedding_model_name", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.device = model_config.get("embedding_device", "cuda")

        # Performance settings
        perf_config = config.get("performance", {})
        self.batch_size = perf_config.get("batch_size", 32)

    def initialize_model(self) -> None:
        """
        Lazy load the embedding model.

        Falls back to CPU if GPU unavailable.
        Only loads when first needed.

        Implements fail-soft: logs errors but doesn't crash.
        """
        if self.model is not None:
            # Model already loaded
            return

        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            error_msg = "sentence-transformers not available. Cannot initialize model."
            self.logger.error(error_msg)
            raise ImportError(error_msg)

        try:
            # Determine device (with fallback)
            target_device = self.device

            # Check if CUDA is available if device is 'cuda'
            if target_device == "cuda":
                try:
                    import torch

                    if not torch.cuda.is_available():
                        self.logger.warning(
                            "CUDA requested but not available. Falling back to CPU."
                        )
                        target_device = "cpu"
                except ImportError:
                    self.logger.warning("PyTorch not available. Using CPU.")
                    target_device = "cpu"

            # Load model
            self.logger.info(
                f"Loading embedding model: {self.model_name} on {target_device}"
            )
            self.model = SentenceTransformer(self.model_name, device=target_device)

            # Update device if it was changed
            if target_device != self.device:
                self.device = target_device
                self.logger.info(
                    f"Model loaded on {target_device} (fallback from {self.device})"
                )
            else:
                self.logger.info(f"Model loaded successfully on {target_device}")

        except Exception as e:
            # Try CPU fallback if GPU failed
            if self.device == "cuda":
                self.logger.warning(
                    f"GPU loading failed: {e}. Attempting CPU fallback..."
                )
                try:
                    self.device = "cpu"
                    self.model = SentenceTransformer(self.model_name, device="cpu")
                    self.logger.info("Model loaded successfully on CPU (fallback)")
                except Exception as cpu_error:
                    error_msg = f"Failed to load model on both GPU and CPU: {cpu_error}"
                    self.logger.error(error_msg)
                    raise RuntimeError(error_msg) from cpu_error
            else:
                error_msg = f"Failed to load embedding model: {e}"
                self.logger.error(error_msg)
                raise RuntimeError(error_msg) from e

    def generate_embeddings(self, chunks: List[Document]) -> List[List[float]]:
        """
        Generate embeddings for chunks.

        Uses batch processing for efficiency.
        Shows progress with tqdm.

        Implements fail-soft: returns empty list on error instead of crashing.

        Args:
            chunks: List of Document chunks to embed

        Returns:
            List of embedding vectors (one per chunk)
        """
        if not chunks:
            self.logger.warning("No chunks provided for embedding generation")
            return []

        # Initialize model if not already loaded
        if self.model is None:
            try:
                self.initialize_model()
            except Exception as e:
                error_msg = f"Cannot initialize model for embedding generation: {e}"
                self.logger.error(error_msg)
                return []

        try:
            # Extract text from chunks
            texts = [chunk.page_content for chunk in chunks]

            # Generate embeddings with batch processing and progress tracking
            if TQDM_AVAILABLE:
                # Show progress bar
                embeddings = []
                (len(texts) + self.batch_size - 1) // self.batch_size

                with tqdm(
                    total=len(texts), desc="Generating embeddings", unit="chunk"
                ) as pbar:
                    for i in range(0, len(texts), self.batch_size):
                        batch_texts = texts[i : i + self.batch_size]
                        batch_embeddings = self.model.encode(
                            batch_texts,
                            batch_size=len(batch_texts),
                            show_progress_bar=False,
                            normalize_embeddings=True,
                        )
                        embeddings.extend(batch_embeddings.tolist())
                        pbar.update(len(batch_texts))
            else:
                # No progress bar
                embeddings = self.model.encode(
                    texts,
                    batch_size=self.batch_size,
                    show_progress_bar=False,
                    normalize_embeddings=True,
                ).tolist()

            self.logger.info(
                f"Generated {len(embeddings)} embeddings (device: {self.device})"
            )
            return embeddings

        except Exception as e:
            error_msg = f"Error generating embeddings: {str(e)}"
            self.logger.error(error_msg)

            # Try CPU fallback if GPU error
            if self.device == "cuda" and (
                "cuda" in str(e).lower() or "gpu" in str(e).lower()
            ):
                self.logger.warning("GPU error detected. Attempting CPU fallback...")
                try:
                    # Reinitialize on CPU
                    self.model = None
                    self.device = "cpu"
                    self.initialize_model()

                    # Retry on CPU
                    texts = [chunk.page_content for chunk in chunks]
                    embeddings = self.model.encode(
                        texts,
                        batch_size=self.batch_size,
                        show_progress_bar=False,
                        normalize_embeddings=True,
                    ).tolist()

                    self.logger.info(
                        f"Generated {len(embeddings)} embeddings on CPU (fallback)"
                    )
                    return embeddings
                except Exception as fallback_error:
                    error_msg = f"CPU fallback also failed: {fallback_error}"
                    self.logger.error(error_msg)
                    return []

            return []

    def batch_process(
        self, chunks: List[Document], batch_size: int
    ) -> List[List[float]]:
        """
        Process chunks in batches.

        Args:
            chunks: List of Document chunks to process
            batch_size: Number of chunks per batch

        Returns:
            List of embedding vectors
        """
        if not chunks:
            return []

        # Initialize model if needed
        if self.model is None:
            try:
                self.initialize_model()
            except Exception as e:
                self.logger.error(f"Cannot initialize model: {e}")
                return []

        try:
            texts = [chunk.page_content for chunk in chunks]
            embeddings = []

            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i : i + batch_size]
                batch_embeddings = self.model.encode(
                    batch_texts,
                    batch_size=len(batch_texts),
                    show_progress_bar=False,
                    normalize_embeddings=True,
                )
                embeddings.extend(batch_embeddings.tolist())

            return embeddings

        except Exception as e:
            error_msg = f"Error in batch processing: {str(e)}"
            self.logger.error(error_msg)
            return []

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get model information for logging.

        Returns:
            Dictionary with model details:
            - model_name: Name of the model
            - device: Device being used (cuda/cpu)
            - batch_size: Batch size for processing
            - is_loaded: Whether model is loaded
            - embedding_dimension: Dimension of embeddings (if model loaded)
        """
        info = {
            "model_name": self.model_name,
            "device": self.device,
            "batch_size": self.batch_size,
            "is_loaded": self.model is not None,
        }

        if self.model is not None:
            try:
                # Get embedding dimension by encoding a test string
                test_embedding = self.model.encode(["test"], show_progress_bar=False)
                info["embedding_dimension"] = len(test_embedding[0])
            except Exception:
                info["embedding_dimension"] = None

        return info


class ChromaDBManager:
    """
    Manages the knowledge database where we store learned information.

    ChromaDB is like a smart library that stores:
    - Text chunks from your books
    - Vector embeddings (mathematical representations)
    - Metadata (which book, which page)

    Why ChromaDB? It's designed for AI applications:
    - Fast similarity search (find relevant information quickly)
    - Persistent storage (data saved to disk)
    - Efficient for large amounts of text

    Think of it as a librarian that:
    - Organizes all your book knowledge
    - Finds relevant information when you ask questions
    - Remembers where each piece of information came from

    Responsibilities:
    - Set up the database collection
    - Store text chunks with their embeddings
    - Detect duplicate files (don't process same book twice)
    - Track metadata (source file, page numbers)
    - Provide statistics (how many documents stored)
    - Support backup operations

    Example:
        >>> manager = ChromaDBManager(config, logger)
        >>> manager.initialize_collection()
        >>> manager.add_documents(chunks, embeddings, file_hash, metadata)
        >>> stats = manager.get_collection_stats()
        >>> print(f"Database contains {stats['document_count']} documents")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize ChromaDB manager with CLARA dual collection support.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self.client = None
        self.collection = None
        self.deep_collection = None  # CLARA deep collection

        # Load from existing config structure
        chroma_config = config.get("chromadb", {})
        self.collection_name = chroma_config.get(
            "collection_name", "alp_knowledge_base"
        )
        self.persist_directory = chroma_config.get(
            "persist_directory", "data/chroma_db"
        )
        self.distance_metric = chroma_config.get("distance_metric", "cosine")

        # Load CLARA configuration for deep collection
        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)
        self.deep_collection_name = clara_config.get(
            "deep_collection_name", "alp_deep_knowledge_base"
        )
        self.compression_threshold = clara_config.get("compression_threshold", 4096)

    def initialize_collection(self) -> None:
        """
        Initialize ChromaDB collection with CLARA dual collection support.

        Creates both standard and deep collections if they don't exist.
        Loads existing collections if they do.

        Implements fail-soft: logs errors but doesn't crash.
        """
        # If already initialized, skip
        if (
            self.collection is not None
            and self.client is not None
            and (not self.clara_enabled or self.deep_collection is not None)
        ):
            return

        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Install with: pip install chromadb"
            self.logger.error(error_msg)
            return

        try:
            # Ensure persist directory exists
            os.makedirs(self.persist_directory, exist_ok=True)

            # Initialize ChromaDB client with persistence
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )

            # Initialize standard collection
            self._initialize_single_collection(self.collection_name, "standard")

            # Initialize deep collection if CLARA is enabled
            if self.clara_enabled:
                self._initialize_single_collection(self.deep_collection_name, "deep")

            self.logger.info(
                f"ChromaDB collections initialized (standard: {self.collection_name}, deep: {self.deep_collection_name if self.clara_enabled else 'disabled'})"
            )

        except Exception as e:
            error_msg = f"Error initializing ChromaDB collections: {str(e)}"
            self.logger.error(error_msg)
            # Don't set to None if it was already initialized
            if self.collection is None:
                self.client = None
                self.collection = None
                self.deep_collection = None

    def _initialize_single_collection(
        self, collection_name: str, collection_type: str
    ) -> None:
        """
        Initialize a single ChromaDB collection.

        Args:
            collection_name: Name of the collection to initialize
            collection_type: Type ('standard' or 'deep') for logging
        """
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=collection_name)
            self.logger.info(
                f"Loaded existing {collection_type} ChromaDB collection: {collection_name}"
            )
        except Exception:
            # Collection doesn't exist, create it
            try:
                collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": self.distance_metric},
                )
                self.logger.info(
                    f"Created new {collection_type} ChromaDB collection: {collection_name}"
                )
            except Exception as create_error:
                # Collection might have been created between get and create
                try:
                    collection = self.client.get_collection(name=collection_name)
                    self.logger.info(
                        f"Loaded existing {collection_type} ChromaDB collection: {collection_name} (after create attempt)"
                    )
                except Exception:
                    raise create_error from None

        # Store in appropriate attribute
        if collection_type == "standard":
            self.collection = collection
        elif collection_type == "deep":
            self.deep_collection = collection

    def should_use_deep_collection(self, context_length: int) -> bool:
        """
        Determine if deep collection should be used based on context length.

        Args:
            context_length: Length of text context in characters

        Returns:
            True if deep collection should be used, False for standard
        """
        if not self.clara_enabled:
            return False

        # Use compression threshold from config
        threshold_tokens = self.compression_threshold
        # Rough estimation: 1 token ≈ 4 characters
        threshold_chars = threshold_tokens * 4

        return context_length > threshold_chars

    def _create_parent_summary(self, chunks: List[Any], max_length: int = 1000) -> str:
        """
        Create a parent summary using "Smart Truncation" strategy.

        Instead of using an LLM (which requires API calls), we use:
        - First 100 chars (usually title/intro)
        - Last 100 chars (usually conclusion)

        This preserves context while staying local/offline (Sovereign AI principle).

        Args:
            chunks: List of document chunks for this parent
            max_length: Maximum length of summary (default: 1000)

        Returns:
            Parent summary text
        """
        if not chunks:
            return ""

        # Combine all chunk texts
        full_text = " ".join(
            [
                chunk.page_content if hasattr(chunk, "page_content") else str(chunk)
                for chunk in chunks
            ]
        )

        # If text is short enough, use the whole thing
        if len(full_text) <= max_length:
            return full_text

        # Smart truncation: take beginning and end
        prefix_length = min(100, max_length // 2)
        suffix_length = min(100, max_length // 2)

        prefix = full_text[:prefix_length]
        suffix = full_text[-suffix_length:]

        summary = f"{prefix} ... {suffix}"

        # Ensure we don't exceed max_length
        if len(summary) > max_length:
            summary = summary[:max_length]

        return summary

    def _generate_parent_id(
        self, metadata: Dict[str, Any], page_number: Optional[int] = None
    ) -> str:
        """
        Generate a unique parent ID based on source type.

        Parent ID formats:
        - PDF: {filename}_page_{page_num}
        - YouTube: {video_id}_segment_{start_minute}
        - Code: {filepath}

        Args:
            metadata: File metadata containing source_file
            page_number: Page number for PDFs

        Returns:
            Unique parent identifier string
        """
        import re

        source_file = metadata.get("source_file", "unknown")
        filename = os.path.basename(source_file)

        # Sanitize filename (remove extension for cleaner IDs)
        base_name = os.path.splitext(filename)[0]
        # Replace spaces and special chars with underscores
        safe_name = re.sub(r"[^\w\-]", "_", base_name)

        if page_number is not None:
            # PDF page
            return f"{safe_name}_page_{page_number}"
        elif "video_id" in metadata:
            # YouTube segment
            segment_start = metadata.get("segment_start_minute", 0)
            video_id = metadata.get("video_id", "unknown")
            return f"{video_id}_segment_{segment_start}"
        elif "code_file" in metadata:
            # Code file
            code_file = metadata.get("code_file", "unknown")
            return code_file.replace(os.sep, "_")
        else:
            # Generic fallback
            return f"{safe_name}_doc"

    def add_documents(
        self,
        chunks: List[Any],
        embeddings: List[List[float]],
        file_hash: str,
        metadata: Dict[str, Any],
        parent_id: Optional[str] = None,
    ) -> bool:
        """
        Add documents to collection with metadata.

        Metadata structure:
        {
            "source_file": "path/to/file.pdf",
            "file_hash": "sha256_hash",
            "page_number": 1,
            "chunk_index": 0,
            "processed_at": "2026-01-01T12:00:00Z"
        }

        Implements fail-soft: returns False on error instead of crashing.

        Args:
            chunks: List of document chunks (LangChain Document objects)
            embeddings: List of embedding vectors
            file_hash: SHA256 hash of source file
            metadata: Additional metadata dictionary

        Returns:
            True if successful, False otherwise
        """
        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Cannot add documents."
            self.logger.error(error_msg)
            return False

        # Initialize collection if not already initialized
        if self.collection is None:
            try:
                self.initialize_collection()
            except Exception as e:
                error_msg = f"Cannot initialize collection: {str(e)}"
                self.logger.error(error_msg)
                return False

        if self.collection is None:
            error_msg = "ChromaDB collection not initialized"
            self.logger.error(error_msg)
            return False

        if not chunks or not embeddings:
            self.logger.warning("No chunks or embeddings provided")
            return False

        if len(chunks) != len(embeddings):
            error_msg = (
                f"Mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings"
            )
            self.logger.error(error_msg)
            return False

        try:
            # Extract texts from chunks
            texts = [
                chunk.page_content if hasattr(chunk, "page_content") else str(chunk)
                for chunk in chunks
            ]

            # Calculate total context length to determine collection
            total_context_length = sum(len(text) for text in texts)
            use_deep = self.should_use_deep_collection(total_context_length)

            if use_deep and self.clara_enabled:
                return self._add_documents_to_deep_collection(
                    chunks, embeddings, file_hash, metadata, parent_id
                )
            else:
                return self._add_documents_to_standard_collection(
                    chunks, embeddings, file_hash, metadata, parent_id
                )

        except Exception as e:
            error_msg = f"Error adding documents to ChromaDB: {str(e)}"
            self.logger.error(error_msg)
            return False

    def _add_documents_to_standard_collection(
        self,
        chunks: List[Any],
        embeddings: List[List[float]],
        file_hash: str,
        metadata: Dict[str, Any],
        parent_id: Optional[str] = None,
    ) -> bool:
        """
        Add documents to the standard ChromaDB collection with parent-child support.

        Implements hierarchical indexing:
        1. Creates a parent document (page/segment summary)
        2. Stores child chunks with parent_id reference

        Args:
            chunks: List of document chunks
            embeddings: List of embedding vectors
            file_hash: SHA256 hash of source file
            metadata: Additional metadata
            parent_id: Unique identifier for the parent container

        Returns:
            True if successful, False otherwise
        """
        try:
            # Extract texts from chunks
            texts = [
                chunk.page_content if hasattr(chunk, "page_content") else str(chunk)
                for chunk in chunks
            ]

            # Generate parent_id if not provided
            if parent_id is None:
                page_number = metadata.get("page_number")
                parent_id = self._generate_parent_id(metadata, page_number)

            # Step 1: Create and store parent document
            parent_summary = self._create_parent_summary(chunks)

            if parent_summary:
                # Generate embedding for parent summary
                parent_embedding = self._generate_parent_embedding(parent_summary)

                if parent_embedding:
                    parent_metadata = {
                        **metadata,
                        "type": "parent",
                        "parent_id": parent_id,
                        "child_count": len(chunks),
                        "file_hash": file_hash,
                        "processed_at": format_timestamp(),
                    }

                    # Convert to strings for ChromaDB
                    parent_metadata_str = {
                        k: str(v) if v is not None else ""
                        for k, v in parent_metadata.items()
                    }

                    # Add parent to collection
                    parent_doc_id = f"{file_hash}_parent_{parent_id}"
                    self.collection.add(
                        embeddings=[parent_embedding],
                        documents=[parent_summary],
                        metadatas=[parent_metadata_str],
                        ids=[parent_doc_id],
                    )

                    self.logger.debug(
                        f"Added parent document: {parent_id} ({len(chunks)} children)"
                    )

            # Step 2: Store child chunks with parent reference
            metadatas = []
            ids = []

            for idx, chunk in enumerate(chunks):
                # Get chunk metadata (from LangChain Document or dict)
                chunk_metadata = {}
                if hasattr(chunk, "metadata"):
                    chunk_metadata = chunk.metadata.copy()
                elif isinstance(chunk, dict) and "metadata" in chunk:
                    chunk_metadata = chunk["metadata"].copy()

                # Merge with provided metadata and add parent-child fields
                combined_metadata = metadata.copy()
                combined_metadata.update(chunk_metadata)
                combined_metadata["type"] = "child"
                combined_metadata["parent_id"] = parent_id
                combined_metadata["collection_type"] = "standard"

                # Ensure file_hash is in metadata
                combined_metadata["file_hash"] = file_hash

                # Add processed timestamp if not present
                if "processed_at" not in combined_metadata:
                    combined_metadata["processed_at"] = format_timestamp()

                # Convert all metadata values to strings (ChromaDB requirement)
                string_metadata = {}
                for key, value in combined_metadata.items():
                    if value is None:
                        string_metadata[key] = ""
                    elif isinstance(value, (str, int, float, bool)):
                        string_metadata[key] = str(value)
                    else:
                        string_metadata[key] = str(value)

                metadatas.append(string_metadata)

                # Generate unique ID for each chunk
                # Format: file_hash_parent_id_chunk_index
                chunk_id = f"{file_hash}_{parent_id}_chunk_{idx}"
                ids.append(chunk_id)

            # Add children to standard collection
            self.collection.add(
                embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids
            )

            self.logger.info(
                f"Added {len(chunks)} documents to standard ChromaDB collection "
                f"(file_hash: {file_hash[:16]}..., parent: {parent_id})"
            )
            return True

        except Exception as e:
            error_msg = f"Error adding documents to standard collection: {str(e)}"
            self.logger.error(error_msg)
            return False

    def _generate_parent_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding for parent summary.

        Uses the same embedding model as chunks for consistency.

        Args:
            text: Parent summary text

        Returns:
            Embedding vector or None if generation fails
        """
        try:
            # Import sentence transformers if available
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError:
                self.logger.warning(
                    "sentence-transformers not available for parent embedding"
                )
                return None

            # Use a simple embedding approach (we could cache the model)
            # For now, use a lightweight model or existing embedding generator
            model_name = self.config.get("model", {}).get(
                "embedding_model_name", "sentence-transformers/all-MiniLM-L6-v2"
            )

            model = SentenceTransformer(model_name)
            embedding = model.encode(text, normalize_embeddings=True)

            return embedding.tolist()

        except Exception as e:
            self.logger.warning(f"Failed to generate parent embedding: {e}")
            return None

    def _add_documents_to_deep_collection(
        self,
        chunks: List[Any],
        embeddings: List[List[float]],
        file_hash: str,
        metadata: Dict[str, Any],
        parent_id: Optional[str] = None,
    ) -> bool:
        """
        Add documents to the deep CLARA ChromaDB collection using memory tokens.

        Args:
            chunks: List of document chunks
            embeddings: List of embedding vectors (not used for deep collection)
            file_hash: SHA256 hash of source file
            metadata: Additional metadata

        Returns:
            True if successful, False otherwise
        """
        try:
            # Initialize CLARA compressor
            clara_compressor = CLARADeepCompressor(self.config, self.logger)

            # Combine all text into single context
            full_context = " ".join(
                [
                    chunk.page_content if hasattr(chunk, "page_content") else str(chunk)
                    for chunk in chunks
                ]
            )

            # Compress to memory tokens
            memory_tokens = clara_compressor.compress_text_deep(full_context)

            if not memory_tokens:
                self.logger.error(
                    "CLARA compression failed, falling back to standard collection"
                )
                return self._add_documents_to_standard_collection(
                    chunks, embeddings, file_hash, metadata
                )

            # Create memory token documents for ChromaDB
            token_texts = []
            token_embeddings = []
            token_metadatas = []
            token_ids = []

            for idx, memory_token in enumerate(memory_tokens):
                # Create a text representation of the memory token
                token_text = f"Memory token {idx + 1}/{len(memory_tokens)} from {metadata.get('source_file', 'unknown')}"
                token_texts.append(token_text)
                token_embeddings.append(memory_token)

                # Prepare metadata for this memory token
                token_metadata = metadata.copy()

                # Generate parent_id if not provided
                if parent_id is None:
                    page_number = metadata.get("page_number")
                    parent_id = self._generate_parent_id(metadata, page_number)

                token_metadata.update(
                    {
                        "collection_type": "deep",
                        "file_hash": file_hash,
                        "token_index": idx,
                        "total_tokens": len(memory_tokens),
                        "compressed_context_length": len(full_context),
                        "processed_at": format_timestamp(),
                        "compression_model": clara_compressor.compression_model_name,
                        "type": "child",
                        "parent_id": parent_id,
                    }
                )

                # Convert all metadata to strings
                string_metadata = {}
                for key, value in token_metadata.items():
                    if value is None:
                        string_metadata[key] = ""
                    elif isinstance(value, (str, int, float, bool)):
                        string_metadata[key] = str(value)
                    else:
                        string_metadata[key] = str(value)

                token_metadatas.append(string_metadata)
                token_ids.append(f"{file_hash}_deep_{idx}")

            # Ensure deep collection is initialized
            if self.deep_collection is None:
                self.initialize_collection()

            # Add to deep collection
            self.deep_collection.add(
                embeddings=token_embeddings,
                documents=token_texts,
                metadatas=token_metadatas,
                ids=token_ids,
            )

            self.logger.info(
                f"Added {len(memory_tokens)} memory tokens to deep ChromaDB collection "
                f"(compressed {len(full_context)} chars, file_hash: {file_hash[:16]}...)"
            )
            return True

        except Exception as e:
            error_msg = f"Error adding documents to deep collection: {str(e)}"
            self.logger.error(error_msg)
            self.logger.info("Falling back to standard collection")
            return self._add_documents_to_standard_collection(
                chunks, embeddings, file_hash, metadata
            )

    def check_duplicate(self, file_hash: str) -> bool:
        """
        Check if file already processed using SHA256 hash.

        Queries ChromaDB metadata for matching file_hash.

        Implements fail-soft: returns False on error (assumes not duplicate).

        Args:
            file_hash: SHA256 hash of file

        Returns:
            True if duplicate found, False otherwise
        """
        if not CHROMADB_AVAILABLE:
            # If ChromaDB not available, assume not duplicate
            return False

        # Initialize collection if not already initialized
        if self.collection is None:
            try:
                self.initialize_collection()
            except Exception as e:
                self.logger.warning(
                    f"Cannot initialize collection for duplicate check: {str(e)}"
                )
                return False

        if self.collection is None:
            # Collection not available, assume not duplicate
            return False

        try:
            # Query collection for documents with matching file_hash
            # Use where clause to filter by file_hash metadata
            results = self.collection.get(
                where={"file_hash": file_hash},
                limit=1,  # Only need to know if any exist
            )

            # If any results found, it's a duplicate
            if results and len(results.get("ids", [])) > 0:
                self.logger.info(
                    f"Duplicate file detected (file_hash: {file_hash[:16]}...)"
                )
                return True

            return False

        except Exception as e:
            # On error, assume not duplicate (fail-soft)
            error_msg = f"Error checking for duplicate: {str(e)}"
            self.logger.warning(error_msg)
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get collection statistics.

        Implements fail-soft: returns minimal stats on error.

        Returns:
            Dictionary with statistics:
            - document_count: Number of documents in collection
            - collection_name: Name of the collection
            - distance_metric: Distance metric used
            - is_initialized: Whether collection is initialized
        """
        stats = {
            "document_count": 0,
            "collection_name": self.collection_name,
            "distance_metric": self.distance_metric,
            "is_initialized": False,
            "persist_directory": self.persist_directory,
        }

        if not CHROMADB_AVAILABLE:
            stats["error"] = "ChromaDB not available"
            return stats

        if self.collection is None:
            stats["error"] = "Collection not initialized"
            return stats

        try:
            # Get count of documents in collection
            # Use peek to get a sample (limit=1) and check total
            try:
                # Get all IDs to count (this is efficient for small collections)
                # For large collections, ChromaDB doesn't provide direct count
                # So we use get() with limit=None to get all IDs
                all_data = self.collection.get(limit=None)
                document_count = len(all_data.get("ids", []))
            except Exception:
                # Fallback: try peek
                peek_data = self.collection.peek(limit=1)
                document_count = len(peek_data.get("ids", [])) if peek_data else 0

            stats["document_count"] = document_count
            stats["is_initialized"] = True

            self.logger.debug(
                f"Collection stats: {document_count} documents in {self.collection_name}"
            )

        except Exception as e:
            error_msg = f"Error getting collection stats: {str(e)}"
            self.logger.warning(error_msg)
            stats["error"] = error_msg

        return stats

    def backup_collection(self, security_manager) -> Optional[str]:
        """
        Backup collection using existing SecurityManager.

        Integrates with SecurityManager.create_backup()
        Follows RULE 5: BACKUP FIRST

        Implements fail-soft: returns None on error instead of crashing.

        Args:
            security_manager: SecurityManager instance

        Returns:
            Backup file path if successful, None otherwise
        """
        if security_manager is None:
            error_msg = "SecurityManager not provided for backup"
            self.logger.error(error_msg)
            return None

        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Cannot backup collection."
            self.logger.error(error_msg)
            return None

        if not os.path.exists(self.persist_directory):
            error_msg = f"ChromaDB directory does not exist: {self.persist_directory}"
            self.logger.error(error_msg)
            return None

        try:
            # Use SecurityManager to create backup
            # Backup the entire persist_directory
            backup_name = f"chromadb_{self.collection_name}"
            backup_path = security_manager.create_backup(
                source_dir=self.persist_directory, backup_name=backup_name
            )

            if backup_path:
                self.logger.info(f"ChromaDB collection backed up: {backup_path}")
                return backup_path
            else:
                error_msg = "Backup creation failed (SecurityManager returned None)"
                self.logger.error(error_msg)
                return None

        except Exception as e:
            error_msg = f"Error backing up ChromaDB collection: {str(e)}"
            self.logger.error(error_msg)
            return None


class CLARADeepCompressor:
    """
    CLARA Deep Learning Compressor for handling large document context.

    This class implements the "Digest" functionality that compresses large text
    into dense "Memory Tokens" that preserve semantic meaning while reducing
    context window requirements.

    Role: ML Engineer - Deep Learning Implementation
    Technology: Pre-trained transformer models for text compression
    Strategy: Lazy loading with CPU/GPU fallback for mixed hardware setups
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize CLARA deep compressor.

        Args:
            config: Configuration dictionary containing CLARA settings
            logger: Logger instance for error tracking
        """
        self.config = config
        self.logger = logger
        self.model = None
        self.tokenizer = None
        self.device = None
        self.is_loaded = False

        # Load CLARA configuration
        clara_config = config.get("clara", {})
        self.compression_model_name = clara_config.get(
            "compression_model", "microsoft/DialoGPT-medium"
        )
        self.memory_token_size = clara_config.get("memory_token_size", 256)
        self.cpu_fallback_enabled = clara_config.get("cpu_fallback_enabled", True)
        self.batch_compression_size = clara_config.get("batch_compression_size", 8)
        self.compression_quality = clara_config.get("compression_quality", 0.85)

        # Performance settings
        perf_config = config.get("performance", {})
        self.batch_size = perf_config.get("batch_size", 32)

    def initialize_model(self) -> bool:
        """
        Lazy load the compression model with hardware detection.

        Implements intelligent device selection:
        - GPU preferred for performance (A100, RTX series)
        - CPU fallback for laptop deployments
        - Memory optimization for constrained environments

        Returns:
            True if model loaded successfully, False otherwise
        """
        if self.is_loaded:
            return True

        if not TRANSFORMERS_AVAILABLE:
            self.logger.error(
                "Transformers library not available for CLARA compression"
            )
            return False

        try:
            # Device detection and selection
            target_device = self._detect_optimal_device()
            self.device = target_device

            self.logger.info(
                f"Loading CLARA compression model: {self.compression_model_name}"
            )
            self.logger.info(f"Target device: {self.device}")

            # Load tokenizer first
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.compression_model_name, trust_remote_code=True, use_fast=True
            )

            # Set pad token if not available
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            # Load model with device-specific optimizations
            model_kwargs = {
                "trust_remote_code": True,
                "low_cpu_mem_usage": True,
                "torch_dtype": torch.float16
                if self.device == "cuda"
                else torch.float32,
            }

            if self.device == "cuda":
                model_kwargs["device_map"] = "auto"

            self.model = AutoModelForCausalLM.from_pretrained(
                self.compression_model_name, **model_kwargs
            )

            # Move to CPU if not using device_map
            if self.device == "cpu" and hasattr(self.model, "to"):
                self.model = self.model.to("cpu")

            self.is_loaded = True
            self.logger.info(
                f"CLARA compression model loaded successfully on {self.device}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to load CLARA model: {str(e)}")

            # Attempt CPU fallback if GPU failed
            if self.cpu_fallback_enabled and self.device != "cpu":
                self.logger.warning("GPU loading failed, attempting CPU fallback...")
                try:
                    self.device = "cpu"
                    self.tokenizer = AutoTokenizer.from_pretrained(
                        self.compression_model_name, trust_remote_code=True
                    )
                    if self.tokenizer.pad_token is None:
                        self.tokenizer.pad_token = self.tokenizer.eos_token

                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.compression_model_name,
                        torch_dtype=torch.float32,
                        trust_remote_code=True,
                    ).to("cpu")

                    self.is_loaded = True
                    self.logger.info(
                        "CLARA model loaded successfully on CPU (fallback)"
                    )
                    return True

                except Exception as fallback_error:
                    self.logger.error(
                        f"CPU fallback also failed: {str(fallback_error)}"
                    )

            return False

    def _detect_optimal_device(self) -> str:
        """
        Detect optimal device for CLARA compression.

        Returns:
            Device string ('cuda' or 'cpu')
        """
        try:
            import torch

            if torch.cuda.is_available():
                # Check GPU memory (need at least 4GB for CLARA)
                gpu_memory = torch.cuda.get_device_properties(0).total_memory
                gpu_memory_gb = gpu_memory / (1024**3)

                if gpu_memory_gb >= 4.0:
                    return "cuda"
                else:
                    self.logger.warning(
                        f"GPU has insufficient memory ({gpu_memory_gb:.1f}GB < 4GB), using CPU"
                    )
                    return "cpu"
            else:
                self.logger.info("CUDA not available, using CPU for CLARA compression")
                return "cpu"
        except ImportError:
            self.logger.warning("PyTorch not available, defaulting to CPU")
            return "cpu"

    def compress_text_deep(self, context: str) -> List[List[float]]:
        """
        Compress raw text into dense memory tokens using CLARA methodology.

        This is the core "Digest" function that transforms large text context
        into compact semantic representations that preserve meaning while fitting
        within AI model context windows.

        Args:
            context: Raw text string to be compressed

        Returns:
            List of memory token vectors (dense embeddings)
            Each token is a list of float values representing semantic content
        """
        if not context or not context.strip():
            self.logger.warning("Empty context provided for deep compression")
            return []

        # Initialize model if not loaded
        if not self.is_loaded:
            if not self.initialize_model():
                self.logger.error("Cannot initialize CLARA compression model")
                return []

        start_time = time.time()
        try:
            # Check fallback conditions
            if self.fallback_manager and not self.fallback_manager.should_use_clara(
                len(context)
            ):
                self.logger.info("Fallback manager recommends standard processing")
                return []

            # Preprocess context
            cleaned_context = self._preprocess_context(context)

            # Tokenize context
            inputs = self.tokenizer(
                cleaned_context,
                return_tensors="pt",
                truncation=True,
                max_length=2048,  # Limit input for efficiency
                padding=True,
            ).to(self.device)

            # Generate compressed representations
            with torch.no_grad():
                # Use model's hidden states as compressed representations
                outputs = self.model(**inputs, output_hidden_states=True)

                # Extract hidden states from middle layers (good balance of abstraction/specificity)
                hidden_states = outputs.hidden_states
                num_layers = len(hidden_states)

                # Use layers from middle 25% of network
                start_layer = int(num_layers * 0.375)
                end_layer = int(num_layers * 0.625)

                compressed_layers = hidden_states[start_layer:end_layer]

                # Average across selected layers and sequence length
                compressed_tensor = (
                    torch.stack(compressed_layers).mean(dim=0).mean(dim=1)
                )

                # Normalize and convert to list
                compressed_tokens = torch.nn.functional.normalize(
                    compressed_tensor, p=2, dim=1
                )

                # Convert to desired memory token size if needed
                if compressed_tokens.size(-1) != self.memory_token_size:
                    # Simple projection to target size
                    if compressed_tokens.size(-1) > self.memory_token_size:
                        compressed_tokens = compressed_tokens[
                            :, : self.memory_token_size
                        ]
                    else:
                        # Pad with zeros if smaller
                        padding_size = self.memory_token_size - compressed_tokens.size(
                            -1
                        )
                        padding = torch.zeros(compressed_tokens.size(0), padding_size)
                        compressed_tokens = torch.cat(
                            [compressed_tokens, padding], dim=1
                        )

                # Convert to Python list
                memory_tokens = compressed_tokens.cpu().numpy().tolist()

            compression_time = time.time() - start_time

            # Monitor performance
            if self.fallback_manager:
                self.fallback_manager.monitor_performance(
                    "compression", compression_time, True
                )

            self.logger.info(
                f"Successfully compressed {len(context)} chars into {len(memory_tokens)} memory tokens in {compression_time:.2f}s"
            )
            return memory_tokens

        except Exception as e:
            compression_time = time.time() - start_time

            # Monitor performance failure
            if self.fallback_manager:
                self.fallback_manager.monitor_performance(
                    "compression", compression_time, False
                )

            self.logger.error(f"Error during deep compression: {str(e)}")
            return []

    def _preprocess_context(self, context: str) -> str:
        """
        Preprocess text context for optimal compression.

        Args:
            context: Raw text string

        Returns:
            Cleaned and preprocessed text
        """
        # Basic preprocessing
        cleaned = context.strip()

        # Remove excessive whitespace
        import re

        cleaned = re.sub(r"\s+", " ", cleaned)

        # Ensure context isn't too long for model
        max_chars = 10000  # Conservative limit
        if len(cleaned) > max_chars:
            cleaned = cleaned[:max_chars]
            self.logger.info(
                f"Truncated context to {max_chars} characters for compression"
            )

        return cleaned

    def batch_compress(self, contexts: List[str]) -> List[List[List[float]]]:
        """
        Compress multiple contexts in batch for improved efficiency.

        Args:
            contexts: List of text contexts to compress

        Returns:
            List of memory token lists (one per context)
        """
        if not contexts:
            return []

        # Initialize model if not loaded
        if not self.is_loaded:
            if not self.initialize_model():
                self.logger.error("Cannot initialize CLARA compression model")
                return [[] for _ in contexts]

        results = []

        # Process in batches to manage memory
        batch_size = min(self.batch_compression_size, len(contexts))

        for i in range(0, len(contexts), batch_size):
            batch_contexts = contexts[i : i + batch_size]
            batch_results = []

            for context in batch_contexts:
                compressed = self.compress_text_deep(context)
                batch_results.append(compressed)

            results.extend(batch_results)

            # Clear GPU memory if using CUDA
            if self.device == "cuda":
                torch.cuda.empty_cache()

        self.logger.info(f"Batch compressed {len(contexts)} contexts")
        return results

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the CLARA compression model.

        Returns:
            Dictionary with model details
        """
        return {
            "model_name": self.compression_model_name,
            "device": self.device,
            "memory_token_size": self.memory_token_size,
            "is_loaded": self.is_loaded,
            "cpu_fallback_enabled": self.cpu_fallback_enabled,
            "batch_compression_size": self.batch_compression_size,
        }


class IngestionOrchestrator:
    """
    The conductor that coordinates the entire book learning process.

    This is the "boss" class that manages all the workers:
    - PDFProcessor (reads PDFs)
    - TextChunker (splits text)
    - EmbeddingGenerator (creates vectors)
    - ChromaDBManager (stores knowledge)

    Think of it like a factory assembly line:
    1. PDF comes in
    2. Text is extracted
    3. Text is split into chunks
    4. Chunks are converted to embeddings
    5. Everything is stored in the database

    Implements fail-soft policy:
    - If one PDF fails, others continue processing
    - Errors are logged but don't crash the system
    - Progress is tracked and reported
    - Statistics are collected

    Responsibilities:
    - Scan directories for PDF files
    - Coordinate all processing steps
    - Handle errors gracefully (fail-soft)
    - Show progress to the user
    - Generate comprehensive reports
    - Update processing history

    Example:
        >>> orchestrator = IngestionOrchestrator(config, logger)
        >>> result = orchestrator.process_single_file("book.pdf")
        >>> if result.success:
        ...     print(f"Created {result.chunks_created} chunks")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize ingestion orchestrator.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger

        # Initialize components
        self.pdf_processor = PDFProcessor(config, logger)
        self.text_chunker = TextChunker(config, logger)
        self.embedding_generator = EmbeddingGenerator(config, logger)
        self.chromadb_manager = ChromaDBManager(config, logger)

        # Initialize CLARA compressor if enabled
        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)
        if self.clara_enabled:
            self.clara_compressor = CLARADeepCompressor(config, logger)

            # Initialize fallback manager
            if FALLBACK_AVAILABLE:
                self.fallback_manager = CLARAFallbackManager(config, logger)
                self.logger.info("CLARA fallback manager initialized")
            else:
                self.fallback_manager = None

            self.logger.info("CLARA deep compressor initialized")
        else:
            self.clara_compressor = None
            self.fallback_manager = None

        # Load from existing config
        paths = config.get("paths", {})
        self.new_books_dir = paths.get("new_books_dir", "data/new_books")

        # Ingestion settings
        ingestion_config = config.get("ingestion", {})
        self.max_file_size_mb = ingestion_config.get("max_file_size_mb", 100)
        self.skip_existing = ingestion_config.get("skip_existing", True)
        self.show_progress = ingestion_config.get("show_progress_bar", True)

    def process_directory(self, directory: Optional[str] = None) -> IngestionReport:
        """
        Process all PDFs in directory.

        Uses:
        - count_files_in_directory() from src.utils
        - validate_pdf_file() from src.utils
        - log_failed_file() from src.utils
        - calculate_file_hash() from src.utils
        - tqdm for progress tracking

        Args:
            directory: Directory to process (uses config default if None)

        Returns:
            IngestionReport with processing results
        """
        import time

        start_time = time.time()

        # Use provided directory or default
        target_directory = directory or self.new_books_dir
        self.logger.info(f"Processing directory: {target_directory}")

        # Check if directory exists
        if not os.path.exists(target_directory):
            error_msg = f"Directory not found: {target_directory}"
            self.logger.error(error_msg)
            return IngestionReport(
                success=False,
                files_processed=0,
                chunks_created=0,
                failed_files=[error_msg],
                processing_time=0.0,
                success_rate=0.0,
            )

        # Get list of PDF files
        try:
            all_files = os.listdir(target_directory)
            pdf_files = [f for f in all_files if f.lower().endswith(".pdf")]
        except Exception as e:
            error_msg = f"Failed to read directory: {e}"
            self.logger.error(error_msg)
            return IngestionReport(
                success=False,
                files_processed=0,
                chunks_created=0,
                failed_files=[error_msg],
                processing_time=0.0,
                success_rate=0.0,
            )

        if not pdf_files:
            self.logger.info("No PDF files found in directory")
            return IngestionReport(
                success=True,
                files_processed=0,
                chunks_created=0,
                failed_files=[],
                processing_time=0.0,
                success_rate=1.0,
            )

        self.logger.info(f"Found {len(pdf_files)} PDF files to process")

        # Process each file
        files_processed = 0
        total_chunks_created = 0
        failed_files = []

        for pdf_file in pdf_files:
            file_path = os.path.join(target_directory, pdf_file)

            self.logger.info(f"Processing: {pdf_file}")

            # Process single file
            result = self.process_single_file(file_path)

            if result.success:
                files_processed += 1
                total_chunks_created += result.chunks_created
                self.logger.info(
                    f"Success: {pdf_file} ({result.chunks_created} chunks)"
                )
            else:
                failed_files.append(f"{pdf_file}: {result.error_message}")
                self.logger.error(f"Failed: {pdf_file} - {result.error_message}")

        # Calculate final statistics
        processing_time = time.time() - start_time
        total_files = len(pdf_files)
        success_rate = files_processed / total_files if total_files > 0 else 0.0

        # Create final report
        report = IngestionReport(
            success=files_processed > 0,
            files_processed=files_processed,
            chunks_created=total_chunks_created,
            failed_files=failed_files,
            processing_time=processing_time,
            success_rate=success_rate,
        )

        # Log summary
        self.logger.info("=" * 60)
        self.logger.info("INGESTION SUMMARY")
        self.logger.info("=" * 60)
        self.logger.info(f"Files processed: {files_processed}/{total_files}")
        self.logger.info(f"Total chunks created: {total_chunks_created}")
        self.logger.info(f"Failed files: {len(failed_files)}")
        self.logger.info(f"Processing time: {processing_time:.2f} seconds")
        self.logger.info(f"Success rate: {success_rate:.1%}")

        return report

    def process_single_file(self, file_path: str) -> ProcessingResult:
        """
        Process a single PDF file through the pipeline.

        Implements fail-soft: errors logged, processing continues.

        Pipeline stages:
        1. Validate PDF
        2. Check for duplicates (if skip_existing enabled)
        3. Extract text
        4. Chunk text
        5. Generate embeddings
        6. Store in ChromaDB
        7. Update processing history

        Args:
            file_path: Path to PDF file

        Returns:
            ProcessingResult with success status and details
        """
        # Start timer for performance tracking
        start_time = time.time()

        # Wrap entire method in try-except for fail-soft error handling
        try:
            # Step 1: Validate file path exists
            if not os.path.exists(file_path):
                error_msg = f"File not found: {file_path}"
                self.logger.error(error_msg)
                log_failed_file(file_path, error_msg, self.config)
                return ProcessingResult(
                    success=False,
                    file_path=file_path,
                    chunks_created=0,
                    error_message=error_msg,
                    processing_time=time.time() - start_time,
                )

            # Step 2: Calculate file hash for duplicate detection
            file_hash = calculate_file_hash(file_path)

            # Step 3: Check for duplicates if skip_existing is enabled
            if self.skip_existing:
                # Ensure ChromaDB is initialized for duplicate check
                if self.chromadb_manager.collection is None:
                    try:
                        self.chromadb_manager.initialize_collection()
                    except Exception as e:
                        self.logger.warning(
                            f"Cannot initialize collection for duplicate check: {e}"
                        )

                if self.chromadb_manager.check_duplicate(file_hash):
                    self.logger.info(
                        f"File already processed (duplicate detected): {file_path}"
                    )
                    return ProcessingResult(
                        success=True,
                        file_path=file_path,
                        chunks_created=0,
                        error_message=None,
                        processing_time=time.time() - start_time,
                    )

            # Step 4: Extract metadata
            metadata = self.pdf_processor.extract_metadata(file_path)
            metadata["source_file"] = file_path
            metadata["file_hash"] = file_hash

            # Step 5: Extract text (page-by-page)
            page_data = self.pdf_processor.extract_text(file_path)
            if page_data is None:
                error_msg = "Text extraction failed"
                self.logger.error(f"{error_msg}: {file_path}")
                log_failed_file(file_path, error_msg, self.config)
                return ProcessingResult(
                    success=False,
                    file_path=file_path,
                    chunks_created=0,
                    error_message=error_msg,
                    processing_time=time.time() - start_time,
                )

            # Ensure ChromaDB collection is initialized before processing pages
            if self.chromadb_manager.collection is None:
                try:
                    self.chromadb_manager.initialize_collection()
                except Exception as e:
                    error_msg = f"Cannot initialize ChromaDB collection: {e}"
                    self.logger.error(f"{error_msg}: {file_path}")
                    log_failed_file(file_path, error_msg, self.config)
                    return ProcessingResult(
                        success=False,
                        file_path=file_path,
                        chunks_created=0,
                        error_message=error_msg,
                        processing_time=time.time() - start_time,
                    )

            # Step 6: Process each page
            total_chunks = 0

            for text_content, page_number in page_data:
                try:
                    # Create page-specific metadata with page_number
                    page_metadata = {**metadata, "page_number": page_number}

                    # Chunk the page text
                    try:
                        chunks = self.text_chunker.chunk_text(
                            text_content, page_metadata
                        )
                        if not chunks:
                            self.logger.warning(
                                f"No chunks created for page {page_number} in {file_path}"
                            )
                            continue
                    except Exception as chunk_error:
                        self.logger.warning(
                            f"Error chunking page {page_number} in {file_path}: {chunk_error}"
                        )
                        continue

                    # Generate embeddings for chunks
                    try:
                        embeddings = self.embedding_generator.generate_embeddings(
                            chunks
                        )
                        if not embeddings or len(embeddings) != len(chunks):
                            self.logger.warning(
                                f"Embedding generation failed for page {page_number} in {file_path}"
                            )
                            continue
                    except Exception as embed_error:
                        self.logger.warning(
                            f"Error generating embeddings for page {page_number} in {file_path}: {embed_error}"
                        )
                        continue

                    # Generate parent ID for this page
                    parent_id = self.chromadb_manager._generate_parent_id(
                        page_metadata, page_number
                    )

                    # Store chunks in ChromaDB with parent-child relationship
                    try:
                        success = self.chromadb_manager.add_documents(
                            chunks, embeddings, file_hash, page_metadata, parent_id
                        )
                        if not success:
                            self.logger.warning(
                                f"Failed to store chunks for page {page_number} in {file_path}"
                            )
                            continue

                        # Accumulate total chunks created
                        total_chunks += len(chunks)
                    except Exception as store_error:
                        self.logger.warning(
                            f"Error storing chunks for page {page_number} in {file_path}: {store_error}"
                        )
                        continue

                except Exception as page_error:
                    # Log page-level error but continue with other pages
                    self.logger.warning(
                        f"Unexpected error processing page {page_number} in {file_path}: {page_error}"
                    )
                    continue

            # Step 7: Save processing history
            processing_time = time.time() - start_time
            try:
                add_processing_record(
                    file_path,
                    "success" if total_chunks > 0 else "failed",
                    self.config,
                    chunks_created=total_chunks,
                    processing_time_seconds=processing_time,
                )
            except Exception as history_error:
                # Log but don't fail if history saving fails
                self.logger.warning(
                    f"Error saving processing history for {file_path}: {history_error}"
                )

            # Step 7.5: Run audit verification (Week 5 - Consistency Check)
            if total_chunks > 0 and AUDIT_AVAILABLE:
                try:
                    self.logger.info(f"Running audit verification for {file_path}")
                    audit_result = audit_verify_document(
                        file_hash, self.config, self.logger
                    )
                    score = audit_result.get("score", 0)
                    total_questions = audit_result.get("total_questions", 3)
                    status = audit_result.get("status", "ERROR")

                    # Print audit score
                    print(f"Audit Score: {score}/{total_questions}")
                    if score < 2:
                        print(
                            f"WARNING: Low confidence ({status}) - document may need review"
                        )
                    else:
                        print(f"Audit Status: {status}")

                    self.logger.info(
                        f"Audit completed: {score}/{total_questions} - {status}"
                    )
                except Exception as audit_error:
                    # Fail-soft: Log audit error but don't crash ingestion
                    error_msg = f"Audit verification failed: {str(audit_error)}"
                    self.logger.warning(error_msg)
                    # Continue processing - audit failure should not stop ingestion

            # Step 8: Return result
            if total_chunks > 0:
                self.logger.info(
                    f"Successfully processed {file_path}: {total_chunks} chunks created in {processing_time:.2f}s"
                )
                return ProcessingResult(
                    success=True,
                    file_path=file_path,
                    chunks_created=total_chunks,
                    error_message=None,
                    processing_time=processing_time,
                )
            else:
                error_msg = "No chunks were created (all pages may have failed)"
                self.logger.warning(f"{error_msg}: {file_path}")
                log_failed_file(file_path, error_msg, self.config)
                return ProcessingResult(
                    success=False,
                    file_path=file_path,
                    chunks_created=0,
                    error_message=error_msg,
                    processing_time=processing_time,
                )

        except Exception as e:
            # Fail-soft: catch all exceptions and return failure result
            error_msg = f"Unexpected error processing file: {str(e)}"
            self.logger.error(f"{error_msg}: {file_path}")
            log_failed_file(file_path, error_msg, self.config)
            return ProcessingResult(
                success=False,
                file_path=file_path,
                chunks_created=0,
                error_message=error_msg,
                processing_time=time.time() - start_time,
            )

    def get_pending_files(self) -> List[str]:
        """
        Get list of files to process.

        Uses:
        - count_files_in_directory() from src.utils
        - validate_pdf_file() from src.utils
        - sanitize_filename() from src.utils

        Returns:
            List of file paths ready for processing
        """
        import glob

        pending_files = []

        # Ensure directory exists
        if not os.path.exists(self.new_books_dir):
            self.logger.warning(
                f"New books directory does not exist: {self.new_books_dir}"
            )
            try:
                os.makedirs(self.new_books_dir, exist_ok=True)
                self.logger.info(f"Created directory: {self.new_books_dir}")
            except Exception as e:
                self.logger.error(f"Failed to create directory: {e}")
            return pending_files

        # Get all PDF files
        pdf_pattern = os.path.join(self.new_books_dir, "*.pdf")
        pdf_files = glob.glob(pdf_pattern)

        if not pdf_files:
            self.logger.info(f"No PDF files found in {self.new_books_dir}")
            return pending_files

        self.logger.info(f"Found {len(pdf_files)} PDF file(s) in {self.new_books_dir}")

        # Process each file
        for file_path in pdf_files:
            try:
                # Check file size
                file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                if file_size_mb > self.max_file_size_mb:
                    self.logger.warning(
                        f"Skipping {os.path.basename(file_path)}: "
                        f"size {file_size_mb:.2f}MB exceeds limit of {self.max_file_size_mb}MB"
                    )
                    continue

                # Validate PDF file
                if not validate_pdf_file(file_path):
                    self.logger.warning(
                        f"Skipping {os.path.basename(file_path)}: invalid PDF file"
                    )
                    continue

                # Check for duplicates if enabled
                if self.skip_existing:
                    try:
                        file_hash = calculate_file_hash(file_path)
                        if self.chromadb_manager.check_duplicate(file_hash):
                            self.logger.info(
                                f"Skipping duplicate: {os.path.basename(file_path)}"
                            )
                            continue
                    except Exception as e:
                        # If duplicate check fails, proceed with processing (fail-soft)
                        self.logger.warning(
                            f"Duplicate check failed for {os.path.basename(file_path)}: {e}"
                        )

                # File passed all checks
                pending_files.append(file_path)

            except Exception as e:
                # Log error but continue processing other files (fail-soft)
                self.logger.error(
                    f"Error checking file {os.path.basename(file_path)}: {e}"
                )
                continue

        # Sort by file size (small to large for faster initial feedback)
        pending_files.sort(key=lambda x: os.path.getsize(x))

        self.logger.info(
            f"Found {len(pending_files)} file(s) ready for processing "
            f"(after filtering duplicates and invalid files)"
        )

        return pending_files

    def generate_report(self) -> IngestionReport:
        """
        Generate comprehensive processing report.

        Returns:
            IngestionReport with statistics
        """
        from src.utils.main import load_processing_history

        try:
            # Get collection stats from ChromaDB
            stats = self.chromadb_manager.get_collection_stats()

            # Load processing history
            history = load_processing_history()
            history_stats = history.get("statistics", {})

            # Calculate metrics
            success_count = history_stats.get("successful", 0)
            failure_count = history_stats.get("failed", 0)
            total_files = success_count + failure_count
            total_chunks = history_stats.get("total_chunks_created", 0)
            processing_time = history_stats.get("total_processing_time_seconds", 0.0)

            # Create and return report
            report = IngestionReport(
                success_count=success_count,
                failure_count=failure_count,
                total_files=total_files,
                total_chunks=total_chunks,
                processing_time=processing_time,
            )

            self.logger.info(
                f"Generated report: {success_count} successful, "
                f"{failure_count} failed, {total_chunks} chunks"
            )

            return report

        except Exception as e:
            # Fail-soft: return minimal report on error
            error_msg = f"Error generating report: {e}"
            self.logger.error(error_msg)
            return IngestionReport(
                success_count=0,
                failure_count=0,
                total_files=0,
                total_chunks=0,
                processing_time=0.0,
            )


# Module-level convenience function
def create_ingestion_orchestrator(
    config: Dict[str, Any], logger: logging.Logger
) -> IngestionOrchestrator:
    """
    Create and initialize an IngestionOrchestrator instance.

    Convenience function for easy instantiation.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        Initialized IngestionOrchestrator
    """
    return IngestionOrchestrator(config, logger)
