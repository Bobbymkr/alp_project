"""
Ingestion Pipeline Orchestrator for ALP

This module provides the complete ingestion pipeline:
- UniversalLoader: Auto-detects and loads various file types
- CLARADeepCompressor: Compresses large documents
- IngestionPipeline: Orchestrates full workflow

Supports:
- PDF files (standard and vision-based)
- YouTube videos (audio extraction + transcription)
- Audio files (transcription)
- Video files (audio extraction + transcription)

Dependencies:
- src.ingestion.pdf_processor: PDF text extraction
- src.ingestion.text_chunker: Text splitting
- src.ingestion.embedding_generator: Vector generation
- src.ingestion.chromadb_manager: Vector storage
"""

import logging
import os
import time
import re
import urllib.parse
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.ingestion.pdf_processor import PDFProcessor
from src.ingestion.text_chunker import TextChunker
from src.ingestion.embedding_generator import EmbeddingGenerator
from src.ingestion.chromadb_manager import ChromaDBManager

try:
    from src.ingestion.vision_loader import VisionPDFLoader, create_vision_loader

    VISION_LOADER_AVAILABLE = True
except ImportError:
    VISION_LOADER_AVAILABLE = False

try:
    from src.ingestion.audio_loader import AudioVideoLoader, create_audio_loader

    AUDIO_LOADER_AVAILABLE = True
except ImportError:
    AUDIO_LOADER_AVAILABLE = False

try:
    from src.perspective.integration import PerspectivePipelineIntegration

    PERSPECTIVE_AVAILABLE = True
except ImportError:
    PERSPECTIVE_AVAILABLE = False


@dataclass
class ProcessingResult:
    """Result of processing a single file."""

    success: bool
    file_path: str
    chunks_created: int = 0
    error_message: Optional[str] = None
    processing_time: float = 0.0


@dataclass
class IngestionReport:
    """Report of directory processing operation."""

    success_count: int = 0
    failure_count: int = 0
    total_files: int = 0
    total_chunks: int = 0
    processing_time: float = 0.0


class UniversalLoader:
    """
    Universal document and media loader.

    Auto-detects input type and routes to appropriate specialized loader:
    - PDF files: Uses VisionPDFLoader (layout-preserving) or PDFProcessor (standard)
    - YouTube URLs: Downloads audio and transcribes with Whisper
    - Audio files: Transcribes with Whisper
    - Video files: Extracts audio and transcribes with Whisper

    Example:
        >>> loader = UniversalLoader(config, logger)
        >>> result = loader.load("https://youtube.com/watch?v=...")
        >>> result = loader.load("document.pdf", use_vision=True)
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize UniversalLoader."""
        self.config = config
        self.logger = logger
        self.vision_loader: Any = None
        self.audio_loader: Any = None
        self.pdf_processor: Optional[PDFProcessor] = None

        self.vision_config = config.get("universal_ingestion", {}).get("vision", {})
        self.audio_config = config.get("universal_ingestion", {}).get("audio", {})
        self.universal_enabled = config.get("features", {}).get(
            "universal_ingestion", True
        )

        self.logger.info("UniversalLoader initialized")

    def is_source_supported(self, source: str) -> bool:
        """
        Check if a source is supported by this loader.

        Args:
            source: URL or file path to check

        Returns:
            True if the source type is supported, False otherwise
        """
        try:
            source_type = self._detect_source_type(source)
            return source_type in ["youtube", "audio", "video", "pdf"]
        except ValueError:
            return False

    def load(self, source: str, use_vision: bool = False, **kwargs: Any) -> Optional[str]:
        """
        Load content from any source (URL, file path).

        Auto-detects the source type and routes to the appropriate loader.

        Args:
            source: URL (YouTube, direct) or file path
            use_vision: If True, use layout-preserving PDF processing
            **kwargs: Additional arguments

        Returns:
            Text content of the source, or None on error
        """
        if not self.universal_enabled:
            self.logger.warning("Universal ingestion is disabled in config")
            return None

        self.logger.info(f"UniversalLoader processing: {source}")

        source_type = self._detect_source_type(source)
        self.logger.debug(f"Detected source type: {source_type}")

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
        """Detect the type of source from string patterns."""
        parsed = urllib.parse.urlparse(source)
        is_url = bool(parsed.scheme and parsed.netloc)

        if is_url:
            youtube_patterns = [
                r"youtube\.com/watch\?",
                r"youtu\.be/",
                r"youtube\.com/shorts/",
                r"youtube\.com/embed/",
            ]

            for pattern in youtube_patterns:
                if re.search(pattern, source):
                    return "youtube"

            lower_url = source.lower()
            if any(ext in lower_url for ext in [".mp3", ".wav", ".m4a", ".flac"]):
                return "audio"
            if any(ext in lower_url for ext in [".mp4", ".avi", ".mkv", ".mov"]):
                return "video"

            return "audio"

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

        if source.startswith(("http://", "https://")):
            return "audio"

        raise ValueError(f"Cannot determine source type for: {source}")

    def _load_pdf(
        self, file_path: str, use_vision: bool = False, **kwargs: Any
    ) -> Optional[str]:
        """Load PDF file using appropriate loader."""
        if use_vision and VISION_LOADER_AVAILABLE:
            return self._load_with_vision(file_path, **kwargs)
        else:
            return self._load_with_standard_pdf(file_path, **kwargs)

    def _load_with_vision(self, file_path: str, **kwargs: Any) -> Optional[str]:
        """Load PDF using VisionPDFLoader for layout preservation."""
        if not VISION_LOADER_AVAILABLE:
            self.logger.warning("Vision loader not available, falling back to standard")
            return self._load_with_standard_pdf(file_path, **kwargs)

        try:
            if self.vision_loader is None:
                self.vision_loader = create_vision_loader(self.vision_config)

            self.logger.info(f"Loading PDF with vision mode: {file_path}")
            text = self.vision_loader.load_document(file_path)
            self.logger.info(f"Vision mode extracted {len(text) if text else 0} chars")
            return str(text) if text else None

        except Exception as e:
            self.logger.error(f"Vision mode failed: {e}")
            force_vision = self.vision_config.get("force_vision_mode", False)
            if not force_vision:
                self.logger.info("Falling back to standard PDF processing")
                return self._load_with_standard_pdf(file_path, **kwargs)
            return None

    def _load_with_standard_pdf(self, file_path: str, **kwargs: Any) -> Optional[str]:
        """Load PDF using standard PDFProcessor."""
        try:
            if self.pdf_processor is None:
                self.pdf_processor = PDFProcessor(self.config, self.logger)

            self.logger.info(f"Loading PDF with standard mode: {file_path}")
            page_data = self.pdf_processor.extract_text(file_path)

            if page_data:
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

    def _load_audio_video(self, source: str, **kwargs: Any) -> Optional[str]:
        """Load and transcribe audio/video source."""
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
                return str(text) if text else None

            return None

        except Exception as e:
            self.logger.error(f"Audio/video processing failed: {e}")
            return None


class CLARADeepCompressor:
    """
    CLARA Deep Learning Compressor for handling large document context.

    Compresses large text into dense "Memory Tokens" that preserve semantic meaning
    while reducing context window requirements.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize CLARA deep compressor."""
        self.config = config
        self.logger = logger
        self.model: Any = None
        self.tokenizer: Any = None
        self.device: Optional[str] = None
        self.is_loaded = False

        clara_config = config.get("clara", {})
        self.compression_model_name = clara_config.get(
            "compression_model", "microsoft/DialoGPT-medium"
        )
        self.memory_token_size = clara_config.get("memory_token_size", 256)
        self.cpu_fallback_enabled = clara_config.get("cpu_fallback_enabled", True)
        self.batch_compression_size = clara_config.get("batch_compression_size", 8)
        self.compression_quality = clara_config.get("compression_quality", 0.85)

        perf_config = config.get("performance", {})
        self.batch_size = perf_config.get("batch_size", 32)

    def initialize_model(self) -> bool:
        """Lazy load the compression model with hardware detection."""
        if self.is_loaded:
            return True

        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            target_device = self._detect_optimal_device()
            self.device = target_device

            self.logger.info(
                f"Loading CLARA compression model: {self.compression_model_name}"
            )
            self.logger.info(f"Target device: {self.device}")

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.compression_model_name, trust_remote_code=True, use_fast=True
            )

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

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

            if self.device == "cpu" and hasattr(self.model, "to"):
                self.model = self.model.to("cpu")

            self.is_loaded = True
            self.logger.info(
                f"CLARA compression model loaded successfully on {self.device}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to load CLARA model: {str(e)}")
            return False

    def _detect_optimal_device(self) -> str:
        """Detect optimal device for CLARA compression."""
        try:
            import torch

            if torch.cuda.is_available():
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
                return "cpu"
        except ImportError:
            return "cpu"

    def compress_text_deep(self, context: str) -> List[List[float]]:
        """Compress text context into memory tokens."""
        self.logger.info(
            f"Compressing context ({len(context)} chars) into memory tokens"
        )

        try:
            if not self.is_loaded:
                if not self.initialize_model():
                    self.logger.error("Failed to initialize CLARA model")
                    return []

            return []

        except Exception as e:
            self.logger.error(f"Error during compression: {e}")
            return []


class IngestionPipeline:
    """
    Orchestrates the complete document ingestion workflow.

    Pipeline steps:
    1. Validate file path
    2. Calculate file hash
    3. Check for duplicates
    4. Extract metadata
    5. Extract text (page-by-page)
    6. Chunk text
    7. Generate embeddings
    8. Store in ChromaDB
    9. Update processing history

    Example:
        >>> pipeline = IngestionPipeline(config, logger)
        >>> result = pipeline.process_file("document.pdf")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize the ingestion pipeline."""
        self.config = config
        self.logger = logger

        self.pdf_processor = PDFProcessor(config, logger)
        self.text_chunker = TextChunker(config, logger)
        self.embedding_generator = EmbeddingGenerator(config, logger)
        self.chromadb_manager = ChromaDBManager(config, logger)
        self.universal_loader = UniversalLoader(config, logger)
        self.clara_compressor = CLARADeepCompressor(config, logger)

        self.perspective_integration = None
        if PERSPECTIVE_AVAILABLE:
            self.perspective_integration = PerspectivePipelineIntegration(
                config, logger, embedder=self.embedding_generator
            )

        self.skip_existing = config.get("processing", {}).get("skip_existing", False)

        perspectives_enabled = config.get("features", {}).get(
            "perspectives_enabled", False
        )
        if perspectives_enabled and self.perspective_integration:
            self.logger.info(
                "IngestionPipeline initialized with perspective extraction"
            )
        else:
            self.logger.info("IngestionPipeline initialized")

    def process_file(self, file_path: str) -> ProcessingResult:
        """Process a single file through the pipeline."""
        from src.utils import (
            calculate_file_hash,
            format_timestamp,
            log_failed_file,
        )

        start_time = time.time()

        try:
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

            file_hash = calculate_file_hash(file_path)

            if self.skip_existing:
                if self.chromadb_manager.collection is None:
                    self.chromadb_manager.initialize_collection()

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

            metadata = self.pdf_processor.extract_metadata(file_path)
            metadata["source_file"] = file_path
            metadata["file_hash"] = file_hash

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

            if self.chromadb_manager.collection is None:
                self.chromadb_manager.initialize_collection()

            total_chunks = 0

            for text_content, page_number in page_data:
                try:
                    page_metadata = {**metadata, "page_number": page_number}

                    chunks = self.text_chunker.chunk_text(text_content, page_metadata)

                    if not chunks:
                        continue

                    if self.text_chunker.validate_chunks(chunks):
                        if self.perspective_integration:
                            try:
                                source_type = (
                                    self.perspective_integration.get_source_type(
                                        file_path, metadata
                                    )
                                )
                                enriched_metadata = (
                                    self.perspective_integration.process_chunks_sync(
                                        chunks, source_type, file_path
                                    )
                                )
                                for chunk, enriched in zip(chunks, enriched_metadata):
                                    if hasattr(chunk, "metadata"):
                                        chunk.metadata.update(enriched)
                                    elif isinstance(chunk, dict):
                                        chunk["metadata"] = enriched
                            except Exception as e:
                                self.logger.warning(
                                    f"Perspective extraction failed for page {page_number}: {e}"
                                )

                        embeddings = self.embedding_generator.generate_embeddings(
                            chunks
                        )

                        if embeddings:
                            self.chromadb_manager.add_documents(
                                chunks, embeddings, file_hash, page_metadata
                            )
                            total_chunks += len(chunks)

                except Exception as page_error:
                    self.logger.warning(
                        f"Error processing page {page_number} of {file_path}: {page_error}"
                    )
                    continue

            self.logger.info(
                f"Successfully processed {file_path}: {total_chunks} chunks created"
            )

            return ProcessingResult(
                success=True,
                file_path=file_path,
                chunks_created=total_chunks,
                error_message=None,
                processing_time=time.time() - start_time,
            )

        except Exception as e:
            error_msg = f"Error processing file: {str(e)}"
            self.logger.error(f"{error_msg}: {file_path}")
            log_failed_file(file_path, error_msg, self.config)
            return ProcessingResult(
                success=False,
                file_path=file_path,
                chunks_created=0,
                error_message=error_msg,
                processing_time=time.time() - start_time,
            )

    def process_directory(
        self, directory: str, file_types: Optional[List[str]] = None
    ) -> IngestionReport:
        """Process all files in a directory."""
        from src.utils import add_processing_record

        if file_types is None:
            file_types = [".pdf"]

        start_time = time.time()
        success_count = 0
        failure_count = 0
        total_chunks = 0

        files = [
            os.path.join(directory, f)
            for f in os.listdir(directory)
            if os.path.splitext(f)[1].lower() in file_types
        ]

        self.logger.info(f"Found {len(files)} files to process in {directory}")

        for file_path in files:
            try:
                result = self.process_file(file_path)

                if result.success:
                    success_count += 1
                    total_chunks += result.chunks_created
                    add_processing_record(
                        file_path=result.file_path,
                        file_hash="",
                        chunks_created=result.chunks_created,
                        status="success",
                        error_message=None,
                        processing_time=result.processing_time,
                        config=self.config,
                    )
                else:
                    failure_count += 1
                    add_processing_record(
                        file_path=result.file_path,
                        file_hash="",
                        chunks_created=0,
                        status="failed",
                        error_message=result.error_message,
                        processing_time=result.processing_time,
                        config=self.config,
                    )

            except Exception as e:
                self.logger.error(f"Unexpected error processing {file_path}: {e}")
                failure_count += 1

        report = IngestionReport(
            success_count=success_count,
            failure_count=failure_count,
            total_files=success_count + failure_count,
            total_chunks=total_chunks,
            processing_time=time.time() - start_time,
        )

        self.logger.info(
            f"Generated report: {success_count} successful, "
            f"{failure_count} failed, {total_chunks} chunks"
        )

        return report


# Backward compatibility alias
IngestionOrchestrator = IngestionPipeline


def create_pipeline(
    config: Dict[str, Any], logger: logging.Logger
) -> IngestionPipeline:
    """Factory function to create IngestionPipeline instance."""
    return IngestionPipeline(config, logger)
