"""
ALP Ingestion Package - Modular Architecture
Version: 1.0
Description: Universal document and media ingestion for ALP

This package contains all ingestion-related components:
- PDF processing (pdf_processor.py)
- Text chunking (text_chunker.py)
- Embedding generation (embedding_generator.py)
- Vector storage (chromadb_manager.py)
- Pipeline orchestration (pipeline.py)
    - UniversalLoader: Auto-detect and load various file types
    - CLARADeepCompressor: Compress large documents
    - IngestionPipeline: Orchestrate full workflow
- Vision-based PDF processing (vision_loader.py)
- Audio/video transcription (audio_loader.py)

Exports:
    PDFProcessor: Extract text from PDF files
    TextChunker: Split text into manageable chunks
    EmbeddingGenerator: Generate vector embeddings
    ChromaDBManager: Store and retrieve vectors
    IngestionPipeline: Orchestrate full workflow
    UniversalLoader: Load various file types
    VisionPDFLoader: Layout-preserving PDF processing
    AudioVideoLoader: Audio/video transcription
    CLARADeepCompressor: Deep document compression
"""

from .pdf_processor import PDFProcessor, create_pdf_processor
from .text_chunker import TextChunker, create_text_chunker
from .embedding_generator import EmbeddingGenerator, create_embedding_generator
from .chromadb_manager import ChromaDBManager, create_chromadb_manager
from .pipeline import (
    IngestionPipeline,
    IngestionOrchestrator,
    ProcessingResult,
    IngestionReport,
    UniversalLoader,
    CLARADeepCompressor,
    create_pipeline,
)
from .vision_loader import VisionPDFLoader, create_vision_loader
from .audio_loader import AudioVideoLoader, create_audio_loader

__all__ = [
    "PDFProcessor",
    "create_pdf_processor",
    "TextChunker",
    "create_text_chunker",
    "EmbeddingGenerator",
    "create_embedding_generator",
    "ChromaDBManager",
    "create_chromadb_manager",
    "IngestionPipeline",
    "IngestionOrchestrator",
    "ProcessingResult",
    "IngestionReport",
    "UniversalLoader",
    "CLARADeepCompressor",
    "create_pipeline",
    "VisionPDFLoader",
    "create_vision_loader",
    "AudioVideoLoader",
    "create_audio_loader",
]
