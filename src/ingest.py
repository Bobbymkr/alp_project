"""
PDF Ingestion Module for ALP
Version: 1.0 (Refactored - Phase 1 Complete)
Description: Handles PDF processing, text chunking, embedding generation, and vector storage
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code

ARCHITECTURE NOTE (Phase 1 Refactoring):
This module now serves as a backward compatibility wrapper. The core logic has been extracted
into separate modules under src/ingestion/:

    src/ingestion/
    ├── __init__.py              # Package exports
    ├── pdf_processor.py         # PDF text extraction
    ├── text_chunker.py          # Text splitting
    ├── embedding_generator.py   # Vector generation
    ├── chromadb_manager.py      # Vector storage
    ├── pipeline.py              # Orchestration (UniversalLoader, CLARA, IngestionPipeline)

This module re-exports all classes for backward compatibility with existing code.

NEW RECOMMENDED IMPORTS:
    from src.ingestion import PDFProcessor, TextChunker, EmbeddingGenerator
    from src.ingestion import ChromaDBManager, IngestionPipeline, UniversalLoader

BACKWARD COMPATIBLE IMPORTS (still work):
    from src.ingest import PDFProcessor, TextChunker, IngestionOrchestrator
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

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

# Import pipeline module (contains UniversalLoader, CLARADeepCompressor, IngestionPipeline)
from src.ingestion.pipeline import (
    IngestionPipeline,
    IngestionOrchestrator,
    ProcessingResult,
    IngestionReport,
    UniversalLoader,
    CLARADeepCompressor,
    create_pipeline,
)

# Re-export for backward compatibility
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

# Import CLARA fallback manager
try:
    from src.clara_fallback import CLARAFallbackManager

    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False

# Audit module for consistency checking
try:
    from src.audit import verify_document as audit_verify_document

    AUDIT_AVAILABLE = True
except ImportError:
    AUDIT_AVAILABLE = False

# Transformers for CLARA compression
try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False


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


# Backward compatibility aliases (deprecated - use imports from src.ingestion instead)
UniversalLoader = UniversalLoader
CLARADeepCompressor = CLARADeepCompressor
IngestionPipeline = IngestionPipeline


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
