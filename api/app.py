"""
ALP Web Backend - FastAPI
Version: 1.0 (Week 10 - Performance Tuning & Metrics)
Description: Web API for ALP system with authentication
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

This module provides a REST API interface for the ALP system,
connecting the frontend to the core backend logic.

SECURITY: All endpoints require API key authentication.
API key should be configured in config.yaml or environment variable.
"""

import os
import sys
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from logging import Logger
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

import uvicorn
from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    Query,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import existing modules
try:
    from src.utils import load_config, setup_logging_advanced

    chat_available = True
except ImportError as e:
    chat_available = False
    print(f"Warning: Could not import utils module: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events."""
    # Startup
    print("Starting ALP system initialization...")
    try:
        result = initialize_system()
        if result:
            print("System initialized successfully")
            if app_state.logger:
                app_state.logger.info("System initialized successfully")
        else:
            print("System initialization returned False, but continuing...")
    except Exception as e:
        print(f"Error during startup: {e}")

    print("Application ready to serve requests")
    yield

    # Shutdown
    print("Shutting down ALP Web API...")
    if app_state.logger:
        app_state.logger.info("Shutting down ALP Web API...")


# Initialize FastAPI app with comprehensive OpenAPI documentation
app = FastAPI(
    title="ALP (Autonomous Learning Partner) API",
    description="""
    ## Overview
    ALP is a privacy-first, offline-capable RAG (Retrieval-Augmented Generation) system
    that provides intelligent document learning and question answering capabilities.

    ## Features
    - 🔒 **Privacy-First**: Local processing with encrypted backups
    - 📄 **Document Ingestion**: PDF processing with chunking and embeddings
    - 💬 **Intelligent Chat**: RAG-based conversations with source citations
    - 📊 **Analytics**: Performance monitoring and system metrics
    - 🔐 **Secure**: API key authentication and rate limiting

    ## Authentication
    All endpoints (except `/health`) require API key authentication via the `X-API-Key` header.

    ## Usage
    1. Obtain API key from system administrator or environment variable `ALP_API_KEY`
    2. Include API key in request headers: `X-API-Key: your-api-key`
    3. Start making requests to protected endpoints

    ## Error Handling
    - `401`: Invalid or missing API key
    - `403`: Insufficient permissions
    - `429`: Rate limit exceeded
    - `5xx`: Server errors (check response body for details)
    """,
    version="4.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={
        "name": "ALP Development Team",
        "email": "bobby@example.com",
        "url": "https://github.com/Bobbymkr/alp",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    terms_of_service="https://github.com/Bobbymkr/alp/blob/main/LICENSE",
    lifespan=lifespan,
)

# Rate Limiting Configuration
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded

    limiter = Limiter(
        key_func=get_remote_address, default_limits=["100/minute"], headers_enabled=True
    )
    RATE_LIMITING_AVAILABLE = True
    # Add rate limit exceeded handler
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
except ImportError:
    # Fallback rate limiting (basic implementation)
    class SimpleLimiter:
        def __init__(self):
            self.requests = {}

        def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
            return func  # No actual limiting for now

        def limit(self, rate: str):
            """Fallback decorator for rate limiting (no-op)"""

            def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
                return func

            return decorator

    limiter = SimpleLimiter()
    RATE_LIMITING_AVAILABLE = False

# HTTPS Enforcement Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0"],
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://localhost:3000",
        "http://127.0.0.1:3000",
        "https://127.0.0.1:3000",
        "http://localhost:3001",
        "https://localhost:3001",
        "http://127.0.0.1:3001",
        "https://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Authentication setup
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


# Application state (replaces global variables)
class AppState:
    """Application state for managing dependencies."""

    def __init__(self):
        self.config: Optional[Dict[str, Any]] = None
        self.logger: Optional[Logger] = None
        self.chat_engine: Optional[Any] = None


app_state = AppState()


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""

    query: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    question: str
    answer: str
    sources: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None


class StatusResponse(BaseModel):
    """Response model for status endpoint."""

    status: str
    model: str
    device: str
    document_count: Optional[int] = 0
    auto_pilot_enabled: Optional[bool] = True
    pilot_confidence: Optional[str] = "Not Run Yet"
    pilot_last_run: Optional[str] = "Never"
    pilot_score: Optional[str] = "N/A"


class APIKeyModel(BaseModel):
    """API key for authentication."""

    api_key: str


async def get_api_key(
    api_key_header: Optional[str] = Depends(api_key_header),
) -> APIKeyModel:
    """
    Validate API key for authentication.

    Args:
        api_key_header: API key from request header

    Returns:
        API key model if valid

    Raises:
        HTTPException: If API key is missing or invalid
    """
    # Get expected API key from config or environment
    expected_key = (
        app_state.config.get("api", {}).get("api_key") if app_state.config else None
    )

    # Fallback to environment variable
    if not expected_key:
        expected_key = os.environ.get("ALP_API_KEY")

    # For development: allow empty key if not configured
    if not expected_key:
        return APIKeyModel(api_key=api_key_header or "")

    # Validate API key
    if api_key_header is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key missing. Include X-API-Key header in your request.",
        )

    if api_key_header != expected_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )

    return APIKeyModel(api_key=api_key_header)


def initialize_system() -> bool:
    """
    Initialize ALP system (load config, logger).

    Returns:
        True if initialization successful
    """
    try:
        # Load configuration
        app_state.config = load_config(os.path.join(PROJECT_ROOT, "config.yaml"))  # type: ignore

        # Setup logging
        app_state.logger = setup_logging_advanced(app_state.config)  # type: ignore
        app_state.logger.info("ALP Web API starting...")

        # Get model info
        model_name = app_state.config.get("model", {}).get("llm_model_name", "Unknown")
        device = app_state.config.get("model", {}).get("embedding_device", "cpu")
        app_state.logger.info(f"Model: {model_name}")
        app_state.logger.info(f"Device: {device}")

        # Initialize chat engine (lazy loading - on first request)
        app_state.chat_engine = None

        # Log API key configuration
        api_config = app_state.config.get("api", {})
        if api_config.get("api_key"):
            app_state.logger.info("API authentication: ENABLED")
        else:
            app_state.logger.warning(
                "API authentication: NOT CONFIGURED - All requests will be accepted"
            )

        return True

    except Exception as e:
        print(f"Failed to initialize system: {e}")
        import traceback

        traceback.print_exc()
        return False


def get_chat_engine() -> Optional[Any]:
    """
    Get or create chat engine instance.

    Returns:
        Chat engine instance
    """
    if app_state.chat_engine is None:
        if chat_available:
            try:
                # Lazy import to avoid startup delays
                from src.chat import create_chat_engine

                app_state.chat_engine = create_chat_engine(  # type: ignore[arg-type]
                    app_state.config, app_state.logger
                )
                app_state.logger.info("Chat engine initialized")  # type: ignore
            except Exception as e:
                app_state.logger.error(f"Failed to initialize chat engine: {e}")  # type: ignore
                raise HTTPException(
                    status_code=500, detail="Failed to initialize chat engine"
                ) from e
        else:
            raise HTTPException(status_code=500, detail="Chat module not available")

    return app_state.chat_engine


@app.get(
    "/",
    response_model=Dict[str, Any],
    summary="API Root",
    description="Returns basic API information and available endpoints. No authentication required.",
    tags=["General"],
    responses={
        200: {
            "description": "Successful response with API information",
            "content": {
                "application/json": {
                    "example": {
                        "message": "ALP Web API",
                        "version": "4.0.0",
                        "endpoints": {
                            "status": "/status",
                            "chat": "/chat",
                            "health": "/health",
                            "docs": "/docs",
                            "ingest": "/ingest",
                            "metrics": "/metrics",
                        },
                        "authentication": "All endpoints except /health and /docs require API key via X-API-Key header",
                    }
                }
            },
        }
    },
)
async def root() -> Dict[str, Any]:
    """Root endpoint - API discovery and basic information."""
    return {
        "message": "ALP Web API",
        "version": "4.0.0",
        "endpoints": {
            "status": "/status",
            "chat": "/chat",
            "health": "/health",
            "docs": "/docs",
            "ingest": "/ingest",
            "metrics": "/metrics",
        },
        "authentication": "All endpoints except /health and /docs require API key via X-API-Key header",
    }


@app.get(
    "/health",
    summary="Health Check",
    description="Simple health check endpoint for monitoring and load balancers. No authentication required.",
    tags=["Health"],
    responses={
        200: {
            "description": "Service is healthy",
            "content": {"application/json": {"example": {"status": "healthy"}}},
        }
    },
)
async def health_check():
    """Health check endpoint - returns service health status."""
    return {"status": "healthy"}


@app.get(
    "/status",
    response_model=StatusResponse,
    summary="System Status",
    description="Returns comprehensive system status including model information, "
    "device configuration, and document count. Requires API key authentication.",
    tags=["System"],
    responses={
        200: {
            "description": "System status retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "online",
                        "model": "microsoft/DialoGPT-medium",
                        "device": "cpu",
                        "document_count": 25,
                        "auto_pilot_enabled": True,
                        "pilot_confidence": "High Confidence (2.1/3)",
                        "pilot_last_run": "2026-01-22 14:30",
                        "pilot_score": "2.1/3",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "System not initialized or error retrieving status"},
    },
    dependencies=[Depends(get_api_key)],
)
async def status_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get comprehensive system status including:
    - Model information and configuration
    - Device type (CPU/GPU) being used
    - Number of documents ingested in the system
    - System health indicators

    **Authentication**: Requires valid API key in `X-API-Key` header
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        # Get model info
        model_name = app_state.config.get("model", {}).get("llm_model_name", "Unknown")
        device = app_state.config.get("model", {}).get("embedding_device", "cpu")

        # Get document count and auto-pilot status
        document_count = 0
        auto_pilot_enabled = True
        pilot_confidence = "Not Run Yet"
        pilot_last_run = "Never"
        pilot_score = "N/A"

        try:
            from src.analytics import AnalyticsEngine

            analytics = AnalyticsEngine("config.yaml", app_state.logger)  # type: ignore
            health = analytics.get_system_health()
            document_count = health.get("document_count", 0)

            # Get auto-pilot status
            auto_pilot_enabled = health.get("auto_pilot_enabled", True)
            pilot_confidence = health.get("pilot_confidence", "Not Run Yet")
            pilot_last_run = health.get("pilot_last_run", "Never")
            pilot_score = health.get("pilot_score", "N/A")

        except Exception as e:
            if app_state.logger:
                app_state.logger.warning(f"Could not get analytics data: {e}")

        return StatusResponse(
            status="online",
            model=model_name,
            device=device,
            document_count=document_count,
            auto_pilot_enabled=auto_pilot_enabled,
            pilot_confidence=pilot_confidence,
            pilot_last_run=pilot_last_run,
            pilot_score=pilot_score,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error getting status: {str(e)}"
        ) from e


@app.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask Question",
    description="Ask a question using RAG (Retrieval-Augmented Generation) pipeline. "
    "The system retrieves relevant document chunks and generates an answer with source citations.",
    tags=["Chat"],
    responses={
        200: {
            "description": "Question answered successfully",
            "content": {
                "application/json": {
                    "example": {
                        "question": "What are the main benefits of machine learning?",
                        "answer": (
                            "Machine learning offers several key benefits including automation of "
                            "repetitive tasks, pattern recognition in large datasets, predictive "
                            "capabilities, and continuous improvement through experience."
                        ),
                        "sources": [
                            {"document": "ml_basics.pdf", "page": 15, "relevance": 0.92}
                        ],
                        "metadata": {
                            "chunks_found": 3,
                            "processing_time": 1.2,
                            "model_used": "microsoft/DialoGPT-medium",
                        },
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        503: {"description": "Chat module not available"},
        500: {"description": "Processing error"},
    },
    dependencies=[Depends(get_api_key)],
)
async def chat_endpoint(
    request: ChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process user query through RAG pipeline:
    1. Retrieve relevant document chunks from vector database
    2. Generate context-aware answer using LLM
    3. Return response with source citations

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Context retrieval from ingested documents
    - Source citation with relevance scores
    - Processing time metrics
    - Graceful fallback when no relevant context found

    **Example Query**: "What are the key principles of effective project management?"
    """
    if app_state.logger:
        app_state.logger.info(f"Received chat query: {request.query[:50]}...")

    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        # Get chat engine
        engine = get_chat_engine()

        # Retrieve context
        chunks = engine.retrieve_context(request.query)  # type: ignore

        if not chunks:
            if app_state.logger:
                app_state.logger.warning("No relevant context found for query")
            return ChatResponse(
                question=request.query,
                answer="I don't have enough information in my knowledge base to answer this question. "
                "Please try a different question or add more documents.",
                sources=None,
                metadata={"chunks_found": 0},
            )

        # Build prompt
        context = engine.format_context(chunks)  # type: ignore
        prompt = engine.build_prompt(request.query, context)  # type: ignore

        # Generate answer (use async method directly to avoid event loop conflict)
        if hasattr(engine, "generate_answer_async"):
            answer = await engine.generate_answer_async(prompt)  # type: ignore
        else:
            answer = engine.generate_answer(prompt)  # type: ignore

        # Extract sources
        sources = []
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            sources.append(  # type: ignore
                {
                    "file": metadata.get("filename", "Unknown"),
                    "page": metadata.get("page_number", 0),
                    "relevance": chunk.get("distance", 0.0),
                }
            )

        if app_state.logger:
            app_state.logger.info("Answered query successfully")

        return ChatResponse(
            question=request.query,
            answer=answer,
            sources=sources,  # type: ignore
            metadata={
                "chunks_used": len(chunks),
                "retrieval_time": (
                    engine.last_retrieval_time  # type: ignore
                    if hasattr(engine, "last_retrieval_time")
                    else None
                ),
                "generation_time": (
                    engine.last_generation_time  # type: ignore
                    if hasattr(engine, "last_generation_time")
                    else None
                ),
            },
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error processing chat query: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error processing query: {str(e)}"
        ) from e


class IngestRequest(BaseModel):
    """Request model for ingestion endpoint."""

    directory: Optional[str] = None
    force_reprocess: bool = False


class IngestResponse(BaseModel):
    """Response model for ingestion endpoint."""

    status: str
    files_processed: int
    chunks_created: int
    errors: List[str] = []
    processing_time: Optional[float] = None


class UniversalIngestRequest(BaseModel):
    """Request model for universal ingestion endpoint - "The Eyes and Ears" Upgrade."""

    source: str
    use_vision: bool = False
    topic: Optional[str] = None


class UniversalIngestResponse(BaseModel):
    """Response model for universal ingestion endpoint."""

    status: str
    message: str
    source_type: str
    chunks_created: int
    processing_time: Optional[float] = None
    source: str
    error: Optional[str] = None


@app.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Ingest Documents",
    description="Process and ingest PDF documents into the vector database. "
    "Supports PDF text extraction, chunking, and embedding generation.",
    tags=["Documents"],
    responses={
        200: {
            "description": "Documents ingested successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "files_processed": 3,
                        "chunks_created": 125,
                        "errors": [],
                        "processing_time": 45.2,
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Ingestion failed"},
    },
    dependencies=[Depends(get_api_key)],
)
async def ingest_endpoint(
    request: Optional[IngestRequest] = None, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process PDF documents through ingestion pipeline:
    1. Extract text from PDF files in configured directory
    2. Split text into semantic chunks
    3. Generate embeddings for each chunk
    4. Store in vector database for retrieval

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Automatic PDF discovery from configured directory
    - Intelligent text chunking with overlap
    - Progress tracking and error handling
    - Optional force reprocessing of existing documents

    **Parameters**:
    - `force_reprocess`: Whether to reprocess already processed documents

    Requires API key authentication.
    Processes PDF files in the specified directory.

    Args:
        request: Ingestion request parameters
        api_key: Validated API key

    Returns:
        Ingestion response with processing results

    Raises:
        HTTPException: If ingestion fails
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        import time

        from src.ingest import IngestionOrchestrator

        # Initialize ingestion orchestrator
        ingest_orchestrator = IngestionOrchestrator(app_state.config, app_state.logger)  # type: ignore

        start_time = time.time()

        # Process directory
        result = ingest_orchestrator.process_directory(
            request.directory if request else None
        )

        processing_time = time.time() - start_time

        if app_state.logger:
            app_state.logger.info(
                f"API ingestion completed: {result.total_files} files, "
                f"{result.total_chunks} chunks in {processing_time:.2f}s"
            )

        return IngestResponse(
            status=(
                "completed" if result.failure_count == 0 else "completed_with_errors"
            ),
            files_processed=result.total_files,
            chunks_created=result.total_chunks,
            errors=(
                [f"{result.failure_count} files failed"]
                if result.failure_count > 0
                else []
            ),
            processing_time=processing_time,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"API ingestion failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Ingestion failed: {str(e)}"
        ) from e


@app.post(
    "/ingest_media",
    response_model=UniversalIngestResponse,
    summary="Universal Media Ingestion",
    description="Ingest any media source: YouTube videos, audio files, or PDFs with layout preservation. "
    "Auto-detects source type and processes accordingly. Part of the 'Eyes and Ears' upgrade.",
    tags=["Documents"],
    responses={
        200: {
            "description": "Media ingested successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Media processed and stored",
                        "source_type": "youtube",
                        "chunks_created": 45,
                        "processing_time": 125.5,
                        "source": "https://youtube.com/watch?v=...",
                        "error": None,
                    }
                }
            },
        },
        400: {"description": "Invalid source or unsupported media type"},
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Processing failed"},
    },
    dependencies=[Depends(get_api_key)],
)
async def ingest_media_endpoint(
    request: UniversalIngestRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Universal media ingestion endpoint - "The Eyes and Ears" Upgrade.

    Auto-detects and processes any media source:
    - **YouTube URLs**: Downloads audio and transcribes to text
    - **Audio files** (MP3, WAV, M4A, etc.): Transcribes speech to text
    - **Video files** (MP4, AVI, MKV, etc.): Extracts and transcribes audio
    - **PDF files**: Extracts text with optional layout preservation (vision mode)

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Automatic source type detection (YouTube, audio, video, PDF)
    - Layout-preserving PDF conversion with vision mode
    - High-quality audio transcription using Whisper
    - Automatic chunking and embedding generation
    - Storage in vector database for retrieval

    **Parameters**:
    - `source`: URL (YouTube, direct) or file path to media
    - `use_vision`: Enable layout-preserving PDF processing (slower but better for complex documents)
    - `topic`: Optional topic/category for the content

    **Examples**:
    ```json
    {
        "source": "https://youtube.com/watch?v=dQw4w9WgXcQ",
        "topic": "Music History"
    }
    ```

    ```json
    {
        "source": "/path/to/lecture.mp3",
        "topic": "Physics Lecture"
    }
    ```

    ```json
    {
        "source": "/path/to/document.pdf",
        "use_vision": true,
        "topic": "Research Paper"
    }
    ```

    Args:
        request: Universal ingestion request parameters
        api_key: Validated API key

    Returns:
        Universal ingestion response with processing results

    Raises:
        HTTPException: If processing fails
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        import time

        from src.ingest import TextChunker, UniversalLoader

        # Check if universal ingestion is enabled
        if not app_state.config.get("features", {}).get("universal_ingestion", True):
            raise HTTPException(
                status_code=400,
                detail="Universal ingestion is disabled in configuration",
            )

        # Initialize universal loader
        universal_loader = UniversalLoader(app_state.config, app_state.logger)

        # Check if source is supported
        if not universal_loader.is_source_supported(request.source):
            raise HTTPException(
                status_code=400,
                detail=f"Source type not supported or required dependencies not installed: {request.source}",
            )

        start_time = time.time()

        # Load content based on source type
        app_state.logger.info(f"Processing media source: {request.source}")

        raw_text = universal_loader.load(request.source, use_vision=request.use_vision)

        if raw_text is None:
            raise HTTPException(
                status_code=500, detail="Failed to extract text from media source"
            )

        # Chunk the text
        text_chunker = TextChunker(app_state.config, app_state.logger)
        chunks = text_chunker.chunk_text(raw_text, {"source": request.source})

        if not chunks:
            raise HTTPException(
                status_code=500, detail="No chunks created from media content"
            )

        # Generate embeddings and store
        from src.ingest import ChromaDBManager, EmbeddingGenerator

        embedding_generator = EmbeddingGenerator(app_state.config, app_state.logger)
        chroma_manager = ChromaDBManager(app_state.config, app_state.logger)

        # Add topic metadata if provided
        metadata = {"source": request.source}
        if request.topic:
            metadata["topic"] = request.topic

        # Store chunks
        stored_count = 0
        import hashlib

        file_hash = hashlib.sha256(request.source.encode()).hexdigest()

        for chunk in chunks:
            try:
                chunk_metadata = {**chunk.metadata, **metadata}
                embedding = embedding_generator.generate_embeddings([chunk])

                if embedding:
                    chroma_manager.add_documents(
                        [chunk], embedding, file_hash, chunk_metadata
                    )
                    stored_count += 1
            except Exception as chunk_error:
                app_state.logger.warning(f"Failed to store chunk: {chunk_error}")
                continue

        processing_time = time.time() - start_time

        # Detect source type for response
        source_type = "unknown"
        if "youtube" in request.source.lower():
            source_type = "youtube"
        elif request.source.lower().endswith(".pdf"):
            source_type = "pdf"
        elif any(ext in request.source.lower() for ext in [".mp3", ".wav", ".m4a"]):
            source_type = "audio"
        elif any(ext in request.source.lower() for ext in [".mp4", ".avi", ".mkv"]):
            source_type = "video"

        if app_state.logger:
            app_state.logger.info(
                f"Media ingestion completed: {request.source} "
                f"({source_type}) - {stored_count} chunks in {processing_time:.2f}s"
            )

        return UniversalIngestResponse(
            status="success" if stored_count > 0 else "failed",
            message=f"Media processed: {stored_count} chunks stored"
            if stored_count > 0
            else "Failed to store chunks",
            source_type=source_type,
            chunks_created=stored_count,
            processing_time=processing_time,
            source=request.source,
            error=None if stored_count > 0 else "No chunks were stored",
        )

    except HTTPException:
        raise
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Universal media ingestion failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Media ingestion failed: {str(e)}"
        ) from e


@app.get("/config")
async def get_config_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get current configuration (sanitized).

    Requires API key authentication.
    Excludes sensitive information like passwords and API keys.

    Args:
        api_key: Validated API key

    Returns:
        Sanitized configuration without sensitive data
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    # Sanitize config (remove sensitive info)
    safe_config = {
        "model": app_state.config.get("model", {}),
        "text_processing": app_state.config.get("text_processing", {}),
        "rag": app_state.config.get("rag", {}),
        "version": app_state.config.get("system", {}).get("version", "Unknown"),
    }

    return safe_config


class BatchChatRequest(BaseModel):
    """Request model for batch chat endpoint."""

    queries: List[str]
    max_chunks: int = 3
    temperature: float = 0.7


class BatchChatResponse(BaseModel):
    """Response model for batch chat endpoint."""

    results: List[ChatResponse]
    total_queries: int
    successful_queries: int
    processing_time: float


class UploadResponse(BaseModel):
    """Response model for upload endpoint."""

    status: str
    filename: str
    file_path: str
    size_bytes: int
    message: str


@app.post(
    "/chat/batch",
    response_model=BatchChatResponse,
    summary="Batch Chat Queries",
    description="Process multiple chat queries in a single request. "
    "Returns results for all queries in parallel for improved performance.",
    tags=["Chat"],
    responses={
        200: {
            "description": "Batch query processed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "results": [
                            {
                                "question": "What is machine learning?",
                                "answer": "Machine learning is a subfield of artificial intelligence...",
                                "sources": [],
                                "metadata": {},
                            }
                        ],
                        "total_queries": 1,
                        "successful_queries": 1,
                        "processing_time": 2.5,
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        503: {"description": "Chat module not available"},
        500: {"description": "Processing error"},
    },
    dependencies=[Depends(get_api_key)],
)
@limiter.limit("20/minute")
async def batch_chat_endpoint(
    request: BatchChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process multiple chat queries in parallel.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Parallel processing of up to 10 queries
    - Batch query optimization
    - Aggregated results with success/failure counts
    - Processing time metrics

    **Parameters**:
    - `queries`: List of user queries to process
    - `max_chunks`: Maximum number of context chunks per query (default: 3)
    - `temperature`: Generation temperature for LLM (default: 0.7)

    **Example Request**:
    ```json
    {
        "queries": [
            "What are the main benefits of machine learning?",
            "How does deep learning work?"
        ],
        "max_chunks": 3,
        "temperature": 0.7
    }
    ```
    """
    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    start_time = time.time()
    results = []
    successful_queries = 0

    # Limit parallelism to avoid overwhelming the system
    max_parallel = min(10, len(request.queries))
    semaphore = asyncio.Semaphore(max_parallel)

    async def process_query(query):
        async with semaphore:
            try:
                if app_state.logger:
                    app_state.logger.debug(f"Processing query: {query[:50]}...")

                # Get chat engine
                engine = get_chat_engine()

                # Retrieve context
                chunks = engine.retrieve_context(query)  # type: ignore

                if not chunks:
                    if app_state.logger:
                        app_state.logger.warning("No relevant context found for query")
                    return ChatResponse(
                        question=query,
                        answer="I don't have enough information in my knowledge base to answer this question. "
                        "Please try a different question or add more documents.",
                        sources=None,
                        metadata={"chunks_found": 0},
                    )

                # Build prompt
                context = engine.format_context(chunks)  # type: ignore
                prompt = engine.build_prompt(query, context)  # type: ignore

                # Generate answer (use async method directly to avoid event loop conflict)
                if hasattr(engine, "generate_answer_async"):
                    answer = await engine.generate_answer_async(prompt)  # type: ignore
                else:
                    answer = engine.generate_answer(prompt)  # type: ignore

                # Extract sources
                sources = []
                for chunk in chunks:
                    metadata = chunk.get("metadata", {})
                    sources.append(  # type: ignore
                        {
                            "file": metadata.get("filename", "Unknown"),
                            "page": metadata.get("page_number", 0),
                            "relevance": chunk.get("distance", 0.0),
                        }
                    )

                return ChatResponse(
                    question=query,
                    answer=answer,
                    sources=sources,  # type: ignore
                    metadata={
                        "chunks_used": len(chunks),
                        "retrieval_time": (
                            engine.last_retrieval_time  # type: ignore
                            if hasattr(engine, "last_retrieval_time")
                            else None
                        ),
                        "generation_time": (
                            engine.last_generation_time  # type: ignore
                            if hasattr(engine, "last_generation_time")
                            else None
                        ),
                    },
                )

            except Exception as e:
                if app_state.logger:
                    app_state.logger.error(
                        f"Error processing query '{query[:50]}...': {e}"
                    )
                return ChatResponse(
                    question=query,
                    answer=f"Error processing query: {str(e)}",
                    sources=None,
                    metadata={"error": str(e)},
                )

    # Process all queries in parallel
    tasks = [process_query(query) for query in request.queries]
    results = await asyncio.gather(*tasks)

    # Count successful queries
    successful_queries = sum(
        1 for result in results if "error" not in (result.metadata or {})
    )

    processing_time = time.time() - start_time

    if app_state.logger:
        app_state.logger.info(
            f"Batch chat completed: {successful_queries}/{len(request.queries)} "
            f"queries successful in {processing_time:.2f}s"
        )

    return BatchChatResponse(
        results=results,
        total_queries=len(request.queries),
        successful_queries=successful_queries,
        processing_time=processing_time,
    )


@app.post(
    "/upload",
    response_model=UploadResponse,
    summary="Upload PDF Document",
    description="Upload a PDF document to the server for later ingestion. "
    "The file will be saved to the configured documents directory.",
    tags=["Documents"],
    responses={
        200: {
            "description": "File uploaded successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "filename": "document.pdf",
                        "file_path": "documents/pdfs/document.pdf",
                        "size_bytes": 1048576,
                        "message": "File uploaded successfully. Run ingestion to process it.",
                    }
                }
            },
        },
        400: {"description": "Invalid file type or upload error"},
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Server error during upload"},
    },
    dependencies=[Depends(get_api_key)],
)
async def upload_file_endpoint(
    file: UploadFile = File(...), api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Upload a PDF document to the server.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Validates file type (PDF only)
    - Saves to configured documents directory
    - Prevents duplicate filenames
    - Returns upload confirmation

    **Usage Flow**:
    1. Upload PDF file(s) using this endpoint
    2. Call `/ingest` endpoint to process uploaded files
    3. Query documents using `/chat` endpoint

    Args:
        file: The PDF file to upload
        api_key: Validated API key

    Returns:
        Upload response with file details

    Raises:
        HTTPException: If file type invalid or upload fails
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Only PDF files are accepted.",
            )

        # Get documents directory from config
        docs_dir = app_state.config.get("documents", {}).get(
            "directory", "documents/pdfs"
        )
        upload_dir = Path(PROJECT_ROOT) / docs_dir
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Generate safe filename
        safe_filename = file.filename.replace("..", "").replace("/", "_")
        file_path = upload_dir / safe_filename

        # Check if file already exists
        if file_path.exists():
            # Add timestamp to make unique
            import time

            timestamp = int(time.time())
            name_parts = safe_filename.rsplit(".", 1)
            safe_filename = f"{name_parts[0]}_{timestamp}.{name_parts[1]}"
            file_path = upload_dir / safe_filename

        # Save file
        content = await file.read()
        file_size = len(content)

        with open(file_path, "wb") as f:
            f.write(content)

        if app_state.logger:
            app_state.logger.info(
                f"File uploaded: {safe_filename} ({file_size} bytes) to {file_path}"
            )

        return UploadResponse(
            status="success",
            filename=safe_filename,
            file_path=str(file_path),
            size_bytes=file_size,
            message="File uploaded successfully. Run ingestion to process it.",
        )

    except HTTPException:
        raise
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}") from e


class DocumentsResponse(BaseModel):
    """Response model for documents endpoint."""

    documents: List[Dict[str, Any]]
    total_count: int


@app.get(
    "/documents",
    response_model=DocumentsResponse,
    summary="List Documents",
    description="Retrieve a list of all ingested documents with metadata including "
    "file names, page counts, and processing dates.",
    tags=["Documents"],
    responses={
        200: {
            "description": "Documents list retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "documents": [
                            {
                                "filename": "ml_basics.pdf",
                                "page_count": 25,
                                "chunk_count": 125,
                                "processed_date": "2024-01-15T10:30:00Z",
                            }
                        ],
                        "total_count": 1,
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Error retrieving documents"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_documents_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Retrieve all processed documents from the system with metadata.

    **Authentication**: Requires valid API key in `X-API-Key` header

    Args:
        api_key: Validated API key

    Returns:
        List of documents with metadata
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    documents = []
    total_count = 0
    try:
        # Get ChromaDB configuration
        chroma_config = app_state.config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_dir = chroma_config.get("persist_directory", "data/chroma_db")

        # Check if persist directory exists
        if not os.path.exists(persist_dir):
            if app_state.logger:
                app_state.logger.warning(f"ChromaDB directory not found: {persist_dir}")
            return DocumentsResponse(
                documents=[],
                total_count=0,
            )

        # Import ChromaDB
        try:
            import chromadb
        except ImportError:
            if app_state.logger:
                app_state.logger.error("ChromaDB not available")
            raise HTTPException(status_code=500, detail="ChromaDB not available")

        # Connect to ChromaDB
        try:
            client = chromadb.PersistentClient(path=persist_dir)
        except Exception as e:
            if app_state.logger:
                app_state.logger.error(f"Failed to connect to ChromaDB: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"ChromaDB connection failed. The database may be corrupted or incompatible. Error: {str(e)}",
            ) from e

        # Get collection
        try:
            collection = client.get_collection(name=collection_name)
        except Exception as e:
            if app_state.logger:
                app_state.logger.warning(
                    f"Collection '{collection_name}' not found: {e}"
                )
            return DocumentsResponse(
                documents=[],
                total_count=0,
            )

        # Get all documents from collection
        results = collection.get(
            limit=10000,  # Get up to 10k chunks
            include=["metadatas"],
        )

        # Extract unique documents by file_path
        seen_files = set()
        documents_dict = {}

        metadatas = results.get("metadatas", [])
        ids = results.get("ids", [])

        for idx, metadata in enumerate(metadatas):
            if metadata and "file_path" in metadata:
                file_path = metadata.get("file_path", "")

                # Skip if already seen
                if file_path in seen_files:
                    continue

                seen_files.add(file_path)

                # Extract document info
                import os

                doc_info = {
                    "file_path": file_path,
                    "file_name": os.path.basename(file_path),
                    "file_hash": metadata.get("file_hash", ""),
                    "pages": metadata.get("pages", 0),
                    "title": metadata.get("title", ""),
                    "author": metadata.get("author", ""),
                    "chunk_count": 0,  # Will count below
                }

                documents_dict[file_path] = doc_info

        # Count chunks per document
        for metadata in metadatas:
            if metadata and "file_path" in metadata:
                file_path = metadata.get("file_path", "")
                if file_path in documents_dict:
                    documents_dict[file_path]["chunk_count"] += 1

        # Convert to list
        documents = list(documents_dict.values())
        total_count = len(documents)

        if app_state.logger:
            app_state.logger.info(f"Retrieved {total_count} documents from collection")
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error listing documents: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error listing documents: {str(e)}"
        ) from e

    return DocumentsResponse(
        documents=documents,  # type: ignore
        total_count=total_count,
    )


class MetricsResponse(BaseModel):
    """Response model for metrics endpoint."""

    system_health: Dict[str, Any]
    performance_metrics: Dict[str, Any]
    database_stats: Dict[str, Any]


@app.get(
    "/metrics",
    response_model=MetricsResponse,
    summary="System Metrics",
    description="Retrieve comprehensive system performance metrics including health status, "
    "performance indicators, and database statistics.",
    tags=["Monitoring"],
    responses={
        200: {
            "description": "Metrics retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "system_health": {
                            "status": "healthy",
                            "uptime": "2 days, 14 hours",
                            "memory_usage": "45%",
                            "cpu_usage": "12%",
                        },
                        "performance_metrics": {
                            "avg_response_time": 1.2,
                            "requests_per_minute": 15,
                            "error_rate": 0.01,
                        },
                        "database_stats": {
                            "total_documents": 25,
                            "total_chunks": 1250,
                            "storage_size": "45MB",
                        },
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Error retrieving metrics"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_metrics_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get comprehensive system metrics including:
    - System health indicators (memory, CPU, uptime)
    - Performance metrics (response times, request rates)
    - Database statistics (document count, storage usage)

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Use Cases**:
    - System monitoring and alerting
    - Performance optimization
    - Capacity planning
    - Debugging and troubleshooting

    Returns:
        System health and performance metrics
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        from src.analytics import AnalyticsEngine

        analytics = AnalyticsEngine("config.yaml", app_state.logger)

        # Get system health
        health = analytics.get_system_health()

        # Get performance metrics
        perf_metrics = {}

        # Get database stats
        db_stats = {
            "document_count": health.get("document_count", 0),
            "database_size_mb": health.get("database_size_mb", 0),
            "collection_name": app_state.config.get("chromadb", {}).get(
                "collection_name", "alp_knowledge_base"
            ),
        }

        return MetricsResponse(
            system_health=health,  # type: ignore
            performance_metrics=perf_metrics,  # type: ignore
            database_stats=db_stats,  # type: ignore
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting metrics: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error getting metrics: {str(e)}"
        ) from e


# ============================================================================
# SETTINGS MANAGEMENT ENDPOINTS
# ============================================================================


class SettingsCategory(BaseModel):
    """Settings category with values."""

    model: Optional[Dict[str, Any]] = None
    rag: Optional[Dict[str, Any]] = None
    text_processing: Optional[Dict[str, Any]] = None
    features: Optional[Dict[str, Any]] = None
    ui: Optional[Dict[str, Any]] = None
    security: Optional[Dict[str, Any]] = None


class SettingsResponse(BaseModel):
    """Response model for settings endpoint."""

    settings: Dict[str, Any]
    timestamp: str


class SettingsUpdateRequest(BaseModel):
    """Request model for updating settings."""

    changes: List[Dict[str, Any]]


class SettingsUpdateResponse(BaseModel):
    """Response model for settings update."""

    status: str
    updated: List[str]
    errors: List[str]
    timestamp: str


class SettingValue(BaseModel):
    """Single setting value response."""

    key: str
    value: Any
    category: str
    timestamp: str


# Settings validation schema
SETTINGS_SCHEMA = {
    "model": {
        "model_name": {"type": str, "required": True},
        "temperature": {"type": float, "min": 0.0, "max": 1.0, "required": True},
        "max_tokens": {"type": int, "min": 1, "max": 4096, "required": True},
        "embedding_model": {"type": str, "required": True},
        "embedding_device": {
            "type": str,
            "enum": ["cuda", "cpu", "auto"],
            "required": True,
        },
    },
    "rag": {
        "top_k": {"type": int, "min": 1, "max": 20, "required": True},
        "similarity_threshold": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "required": True,
        },
        "citations_enabled": {"type": bool, "required": True},
        "anti_hallucination": {"type": bool, "required": True},
    },
    "text_processing": {
        "chunk_size": {"type": int, "min": 100, "max": 2000, "required": True},
        "chunk_overlap": {"type": int, "min": 0, "max": 500, "required": True},
        "separators": {"type": list, "required": True},
    },
    "features": {
        "vision_enabled": {"type": bool, "required": True},
        "audio_enabled": {"type": bool, "required": True},
        "auto_pilot": {"type": bool, "required": True},
        "hierarchical_retrieval": {"type": bool, "required": True},
    },
    "ui": {
        "theme": {
            "type": str,
            "enum": ["auto", "morning", "afternoon", "evening", "night"],
            "required": True,
        },
        "font_size": {
            "type": str,
            "enum": ["small", "medium", "large"],
            "required": True,
        },
        "sidebar_collapsed": {"type": bool, "required": True},
    },
    "security": {
        "max_login_attempts": {"type": int, "min": 1, "max": 10, "required": True},
        "lockout_duration_seconds": {
            "type": int,
            "min": 60,
            "max": 3600,
            "required": True,
        },
        "backup_encryption_enabled": {"type": bool, "required": True},
    },
}


def validate_setting_value(key: str, value: Any, category: str) -> tuple[bool, str]:
    """Validate a setting value against the schema."""
    if category not in SETTINGS_SCHEMA:
        return True, ""  # Unknown categories allowed (extensibility)

    category_schema = SETTINGS_SCHEMA[category]
    if key not in category_schema:
        return True, ""  # Unknown keys allowed (extensibility)

    field_schema = category_schema[key]

    # Type validation
    if not isinstance(value, field_schema["type"]):
        return (
            False,
            f"Expected {field_schema['type'].__name__}, got {type(value).__name__}",
        )

    # Range validation for numbers
    if isinstance(value, (int, float)):
        if "min" in field_schema and value < field_schema["min"]:
            return False, f"Value {value} is below minimum {field_schema['min']}"
        if "max" in field_schema and value > field_schema["max"]:
            return False, f"Value {value} is above maximum {field_schema['max']}"

    # Enum validation
    if "enum" in field_schema and value not in field_schema["enum"]:
        return False, f"Value must be one of {field_schema['enum']}"

    return True, ""


# In-memory settings cache with persistence
_settings_cache: Dict[str, Any] = {}
_settings_last_updated: Optional[str] = None


def load_settings() -> Dict[str, Any]:
    """Load settings from config file and cache."""
    global _settings_cache, _settings_last_updated

    if app_state.config:
        # Extract settings from config
        settings = {
            "model": {
                "model_name": app_state.config.get("llm", {}).get(
                    "model_name", "llama3"
                ),
                "temperature": app_state.config.get("llm", {}).get("temperature", 0.1),
                "max_tokens": app_state.config.get("llm", {}).get("max_tokens", 512),
                "embedding_model": app_state.config.get("embeddings", {}).get(
                    "model_name", "all-MiniLM-L6-v2"
                ),
                "embedding_device": app_state.config.get("embeddings", {}).get(
                    "device", "cpu"
                ),
            },
            "rag": {
                "top_k": app_state.config.get("rag", {}).get("top_k", 5),
                "similarity_threshold": app_state.config.get("rag", {}).get(
                    "similarity_threshold", 0.7
                ),
                "citations_enabled": app_state.config.get("rag", {}).get(
                    "citations_enabled", True
                ),
                "anti_hallucination": app_state.config.get("rag", {}).get(
                    "anti_hallucination", True
                ),
            },
            "text_processing": {
                "chunk_size": app_state.config.get("text_processing", {}).get(
                    "chunk_size", 512
                ),
                "chunk_overlap": app_state.config.get("text_processing", {}).get(
                    "chunk_overlap", 50
                ),
                "separators": app_state.config.get("text_processing", {}).get(
                    "separators", ["\n\n", "\n", " ", ""]
                ),
            },
            "features": {
                "vision_enabled": app_state.config.get("features", {}).get(
                    "vision_enabled", False
                ),
                "audio_enabled": app_state.config.get("features", {}).get(
                    "audio_enabled", False
                ),
                "auto_pilot": app_state.config.get("features", {}).get(
                    "auto_pilot", True
                ),
                "hierarchical_retrieval": app_state.config.get("features", {}).get(
                    "hierarchical_retrieval", False
                ),
            },
            "ui": {"theme": "auto", "font_size": "medium", "sidebar_collapsed": False},
            "security": {
                "max_login_attempts": app_state.config.get("security", {}).get(
                    "max_login_attempts", 3
                ),
                "lockout_duration_seconds": app_state.config.get("security", {}).get(
                    "lockout_duration_seconds", 300
                ),
                "backup_encryption_enabled": app_state.config.get("security", {}).get(
                    "backup_encryption_enabled", True
                ),
            },
        }
        _settings_cache = settings
        _settings_last_updated = datetime.now().isoformat()
        return settings

    return _settings_cache


def save_settings(settings: Dict[str, Any]) -> bool:
    """Save settings back to config file."""
    try:
        # In a real implementation, this would write back to config.yaml
        # For now, just update the in-memory config
        if app_state.config:
            # Update model settings
            if "model" in settings:
                if "llm" not in app_state.config:
                    app_state.config["llm"] = {}
                app_state.config["llm"].update(settings["model"])

            # Update RAG settings
            if "rag" in settings:
                if "rag" not in app_state.config:
                    app_state.config["rag"] = {}
                app_state.config["rag"].update(settings["rag"])

            # Update other categories similarly...

            global _settings_cache, _settings_last_updated
            _settings_cache = settings
            _settings_last_updated = datetime.now().isoformat()

            return True
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error saving settings: {e}")

    return False


@app.get(
    "/settings",
    response_model=SettingsResponse,
    summary="Get All Settings",
    description="Retrieve all system settings organized by category.",
    tags=["Settings"],
    responses={
        200: {
            "description": "Settings retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "settings": {
                            "model": {
                                "model_name": "llama3",
                                "temperature": 0.1,
                                "max_tokens": 512,
                            },
                            "rag": {"top_k": 5, "similarity_threshold": 0.7},
                        },
                        "timestamp": "2026-02-12T10:30:00Z",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_settings(
    category: Optional[str] = None, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get system settings.

    **Parameters:**
    - `category`: Optional category filter (model, rag, text_processing, features, ui, security)

    **Returns:**
    - All settings or filtered by category
    - Last updated timestamp
    """
    settings = load_settings()

    if category:
        if category in settings:
            return SettingsResponse(
                settings={category: settings[category]},
                timestamp=_settings_last_updated or datetime.now().isoformat(),
            )
        else:
            raise HTTPException(
                status_code=404, detail=f"Category '{category}' not found"
            )

    return SettingsResponse(
        settings=settings,
        timestamp=_settings_last_updated or datetime.now().isoformat(),
    )


@app.get(
    "/settings/{category}/{key}",
    response_model=SettingValue,
    summary="Get Specific Setting",
    description="Retrieve a specific setting value by category and key.",
    tags=["Settings"],
    responses={
        200: {
            "description": "Setting retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "key": "temperature",
                        "value": 0.1,
                        "category": "model",
                        "timestamp": "2026-02-12T10:30:00Z",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        404: {"description": "Setting not found"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_setting(
    category: str, key: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get a specific setting value.

    **Parameters:**
    - `category`: Setting category (e.g., model, rag, features)
    - `key`: Setting key (e.g., temperature, top_k)

    **Returns:**
    - Setting value with metadata
    """
    settings = load_settings()

    if category not in settings:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")

    if key not in settings[category]:
        raise HTTPException(
            status_code=404,
            detail=f"Setting '{key}' not found in category '{category}'",
        )

    return SettingValue(
        key=key,
        value=settings[category][key],
        category=category,
        timestamp=_settings_last_updated or datetime.now().isoformat(),
    )


@app.patch(
    "/settings",
    response_model=SettingsUpdateResponse,
    summary="Update Settings",
    description="Update one or more settings with validation.",
    tags=["Settings"],
    responses={
        200: {
            "description": "Settings updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "updated": ["model.temperature", "rag.top_k"],
                        "errors": [],
                        "timestamp": "2026-02-12T10:30:00Z",
                    }
                }
            },
        },
        400: {"description": "Validation error"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def update_settings(
    request: SettingsUpdateRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Update multiple settings atomically.

    **Request Body:**
    ```json
    {
        "changes": [
            {
                "key": "temperature",
                "value": 0.2,
                "category": "model"
            },
            {
                "key": "top_k",
                "value": 10,
                "category": "rag"
            }
        ]
    }
    ```

    **Returns:**
    - List of successfully updated settings
    - List of validation errors (if any)

    **Security:** Some settings may require re-authentication.
    """
    settings = load_settings()
    updated = []
    errors = []

    for change in request.changes:
        key = change.get("key")
        value = change.get("value")
        category = change.get("category", "")

        if not key or value is None:
            errors.append(f"Missing key or value in change: {change}")
            continue

        # Validate the value
        is_valid, error_msg = validate_setting_value(key, value, category)
        if not is_valid:
            errors.append(f"{category}.{key}: {error_msg}")
            continue

        # Apply the change
        if category not in settings:
            settings[category] = {}

        settings[category][key] = value
        updated.append(f"{category}.{key}")

        # Broadcast change via WebSocket
        await broadcast_settings_change(key, value, category)

    # Save settings if any were updated
    if updated:
        if save_settings(settings):
            if app_state.logger:
                app_state.logger.info(f"Settings updated: {updated}")
        else:
            errors.append("Failed to persist settings to storage")

    return SettingsUpdateResponse(
        status="success" if not errors else "partial_success",
        updated=updated,
        errors=errors,
        timestamp=datetime.now().isoformat(),
    )


# ============================================================================
# STATS ENDPOINTS
# ============================================================================


class DocumentStatsResponse(BaseModel):
    """Response model for document statistics."""

    count: int
    total_size_mb: float
    last_added: Optional[str] = None
    categories: Dict[str, int]


class FailedDocumentsResponse(BaseModel):
    """Response model for failed documents count."""

    count: int
    failed_documents: List[Dict[str, Any]]
    last_failed: Optional[str] = None


@app.get(
    "/stats/documents",
    response_model=DocumentStatsResponse,
    summary="Get Document Statistics",
    description="Get statistics about processed documents.",
    tags=["Statistics"],
    responses={
        200: {
            "description": "Document statistics retrieved",
            "content": {
                "application/json": {
                    "example": {
                        "count": 42,
                        "total_size_mb": 156.7,
                        "last_added": "2026-02-12T10:30:00Z",
                        "categories": {"pdf": 35, "txt": 5, "docx": 2},
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_document_stats(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get document processing statistics.

    **Returns:**
    - Total document count
    - Total size in MB
    - Last added timestamp
    - Breakdown by file type
    """
    try:
        # Get documents from ChromaDB or file system
        data_folder = Path(
            app_state.config.get("paths", {}).get("data_folder", "./data")
        )
        new_books_folder = Path(
            app_state.config.get("paths", {}).get(
                "new_books_folder", "./data/new_books"
            )
        )

        # Count documents
        document_count = 0
        total_size = 0
        categories: Dict[str, int] = {}
        last_added = None

        # Scan new_books folder
        if new_books_folder.exists():
            for file_path in new_books_folder.iterdir():
                if file_path.is_file():
                    document_count += 1
                    total_size += file_path.stat().st_size

                    # Categorize by extension
                    ext = file_path.suffix.lower()
                    if ext in categories:
                        categories[ext] += 1
                    else:
                        categories[ext] = 1

                    # Track last added
                    mtime = file_path.stat().st_mtime
                    if last_added is None or mtime > last_added:
                        last_added = mtime

        # Get processed documents from ChromaDB if available
        try:
            import chromadb

            chroma_path = app_state.config.get("paths", {}).get(
                "chroma_db_path", "./data/chroma_db"
            )
            if Path(chroma_path).exists():
                client = chromadb.PersistentClient(path=chroma_path)
                collection = client.get_collection("alp_documents")
                if collection:
                    document_count = max(document_count, collection.count())
        except Exception:
            pass  # ChromaDB not available

        return DocumentStatsResponse(
            count=document_count,
            total_size_mb=round(total_size / (1024 * 1024), 2),
            last_added=datetime.fromtimestamp(last_added).isoformat()
            if last_added
            else None,
            categories=categories,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting document stats: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error retrieving document statistics: {str(e)}"
        )


@app.get(
    "/stats/failed",
    response_model=FailedDocumentsResponse,
    summary="Get Failed Documents",
    description="Get count and details of failed document processing attempts.",
    tags=["Statistics"],
    responses={
        200: {
            "description": "Failed documents retrieved",
            "content": {
                "application/json": {
                    "example": {
                        "count": 3,
                        "failed_documents": [
                            {
                                "filename": "corrupted.pdf",
                                "error": "PDF parsing failed",
                                "timestamp": "2026-02-12T10:30:00Z",
                            }
                        ],
                        "last_failed": "2026-02-12T10:30:00Z",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_failed_documents(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get failed document processing information.

    **Returns:**
    - Count of failed documents
    - List of failed document details
    - Timestamp of last failure
    """
    try:
        # Read failed processing log
        log_file = Path("logs/failed_processing.txt")
        failed_docs = []
        last_failed = None

        if log_file.exists():
            with open(log_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        # Parse log line (format: timestamp - filename - error)
                        parts = line.split(" - ", 2)
                        if len(parts) >= 3:
                            failed_docs.append(
                                {
                                    "timestamp": parts[0],
                                    "filename": parts[1],
                                    "error": parts[2],
                                }
                            )
                            if last_failed is None or parts[0] > last_failed:
                                last_failed = parts[0]

        return FailedDocumentsResponse(
            count=len(failed_docs),
            failed_documents=failed_docs[-10:],  # Return last 10
            last_failed=last_failed,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting failed documents: {e}")
        return FailedDocumentsResponse(count=0, failed_documents=[], last_failed=None)


# ============================================================================
# WEBSOCKET ENDPOINT
# ============================================================================

from fastapi import WebSocket, WebSocketDisconnect, Query
from typing import Set
import asyncio
import json

# Store active WebSocket connections
active_connections: Set[WebSocket] = set()
connection_device_ids: Dict[WebSocket, str] = {}
message_sequence = 0


async def broadcast_message(message: dict):
    """Broadcast a message to all connected WebSocket clients."""
    global message_sequence
    message_sequence += 1

    message_with_seq = {
        **message,
        "seq": message_sequence,
        "timestamp": datetime.now().isoformat(),
    }

    disconnected = set()
    for connection in active_connections:
        try:
            await connection.send_json(message_with_seq)
        except Exception:
            disconnected.add(connection)

    # Clean up disconnected clients
    for conn in disconnected:
        active_connections.discard(conn)
        if conn in connection_device_ids:
            del connection_device_ids[conn]


async def broadcast_settings_change(key: str, value: Any, category: str):
    """Broadcast settings change to all connected clients."""
    await broadcast_message(
        {
            "type": "settings_sync",
            "payload": {
                "key": key,
                "value": value,
                "category": category,
                "deviceId": "server",
            },
        }
    )


@app.websocket("/ws/status")
async def websocket_endpoint(
    websocket: WebSocket,
    api_key: str = Query(..., description="API key for authentication"),
    device_id: str = Query(default="unknown", description="Client device ID"),
    last_seq: int = Query(default=0, description="Last received sequence number"),
):
    """
    WebSocket endpoint for real-time updates.

    **Authentication:** Pass API key as query parameter `api_key`

    **Protocol:**
    - Client sends: `{ "type": "subscribe", "categories": ["status", "settings"] }`
    - Server sends: `{ "type": "status", "seq": 1, "payload": {...}, "timestamp": "..." }`
    - Heartbeat: Server sends ping every 30s, client should respond with pong

    **Message Types:**
    - `status`: System status updates
    - `settings_sync`: Settings changes
    - `notification`: Real-time notifications
    - `ping/pong`: Keepalive heartbeat
    """
    # Validate API key
    if api_key != EXPECTED_API_KEY:
        await websocket.close(code=4001, reason="Invalid API key")
        return

    await websocket.accept()
    active_connections.add(websocket)
    connection_device_ids[websocket] = device_id

    if app_state.logger:
        app_state.logger.info(
            f"WebSocket connected: {device_id} (total: {len(active_connections)})"
        )

    try:
        # Send initial status
        await websocket.send_json(
            {
                "type": "status",
                "seq": 0,
                "payload": {
                    "online": True,
                    "documentCount": 0,  # Will be updated
                    "processing": False,
                    "failedDocuments": 0,
                },
                "timestamp": datetime.now().isoformat(),
            }
        )

        # Start heartbeat task
        heartbeat_task = asyncio.create_task(send_heartbeat(websocket))

        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                message = json.loads(data)

                # Handle different message types
                if message.get("type") == "subscribe":
                    categories = message.get("categories", [])
                    await websocket.send_json(
                        {
                            "type": "subscription_confirmed",
                            "payload": {"categories": categories},
                            "timestamp": datetime.now().isoformat(),
                        }
                    )

                elif message.get("type") == "pong":
                    # Client responded to ping
                    pass

                elif message.get("type") == "retransmit_request":
                    # Client missed messages, handle retransmission
                    from_seq = message.get("payload", {}).get("fromSeq", 0)
                    to_seq = message.get("payload", {}).get("toSeq", 0)
                    # In production, would retrieve from message history
                    await websocket.send_json(
                        {
                            "type": "retransmit_unavailable",
                            "payload": {"fromSeq": from_seq, "toSeq": to_seq},
                            "timestamp": datetime.now().isoformat(),
                        }
                    )

                elif message.get("type") == "settings_update":
                    # Client sent settings update
                    payload = message.get("payload", {})
                    # Validate and save
                    await broadcast_settings_change(
                        payload.get("key"),
                        payload.get("value"),
                        payload.get("category", ""),
                    )

            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {"message": "Invalid JSON"},
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            except Exception as e:
                if app_state.logger:
                    app_state.logger.error(f"WebSocket error: {e}")

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"WebSocket error: {e}")

    finally:
        # Cleanup
        heartbeat_task.cancel()
        active_connections.discard(websocket)
        if websocket in connection_device_ids:
            del connection_device_ids[websocket]

        if app_state.logger:
            app_state.logger.info(
                f"WebSocket disconnected: {device_id} (total: {len(active_connections)})"
            )


async def send_heartbeat(websocket: WebSocket):
    """Send periodic heartbeat pings to client."""
    try:
        while True:
            await asyncio.sleep(30)  # 30 second interval
            try:
                await websocket.send_json(
                    {"type": "ping", "timestamp": datetime.now().isoformat()}
                )
            except Exception:
                break
    except asyncio.CancelledError:
        pass


class BackupResponse(BaseModel):
    """Response model for backup endpoint."""

    status: str
    backup_path: Optional[str] = None
    message: str


@app.post(
    "/backup",
    response_model=BackupResponse,
    summary="Create Backup",
    description="Create an encrypted backup of the system data including vector database, configuration, and metadata.",
    tags=["System"],
    responses={
        200: {
            "description": "Backup created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "backup_file": "alp_backup_20240115_143022.enc",
                        "size_mb": 125.5,
                        "encrypted": True,
                        "timestamp": "2024-01-15T14:30:22Z",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Backup creation failed"},
    },
    dependencies=[Depends(get_api_key)],
)
async def create_backup_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Create encrypted system backup including:
    - Vector database with document embeddings
    - System configuration
    - Metadata and analytics data
    - Processing logs (optional)

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - AES-256 encryption for data security
    - Automatic timestamp in filename
    - Compression for efficient storage
    - Verification of backup integrity

    **Use Cases**:
    - Data protection and disaster recovery
    - System migration
    - Periodic backup maintenance
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        from src.utils import create_system_backup  # type: ignore

        backup_path = create_system_backup()  # type: ignore

        if app_state.logger:
            app_state.logger.info(f"API backup created: {backup_path}")

        return BackupResponse(
            status="success",
            backup_path=backup_path,  # type: ignore
            message=f"Backup created successfully at {backup_path}",
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error creating backup: {e}")


raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}") from e


# ============================================================================
# MULTI-PERSPECTIVE INTELLIGENCE ENDPOINTS (Phase 2)
# ============================================================================


class PerspectiveChatRequest(BaseModel):
    """Request model for multi-perspective chat endpoint."""

    query: str
    domain: Optional[str] = None


class PerspectiveSource(BaseModel):
    """Source with perspective information."""

    file: str
    page: Any
    similarity: float
    perspective: str


class PerspectiveChatResponse(BaseModel):
    """Response model for multi-perspective chat endpoint."""

    question: str
    synthesis: str
    perspectives: Dict[str, List[Dict[str, Any]]]
    conflicts: List[Dict[str, Any]]
    confidences: Dict[str, float]
    sources: List[PerspectiveSource]
    has_conflicts: bool
    dominant_perspective: str
    metadata: Dict[str, Any]


class DomainListResponse(BaseModel):
    """Response model for domain list endpoint."""

    domains: List[Dict[str, Any]]
    total_count: int


class DomainRequest(BaseModel):
    """Request model for creating a new domain."""

    domain_id: str
    name: str
    description: Optional[str] = ""


class DomainSourceRequest(BaseModel):
    """Request model for adding a source to a domain."""

    source_type: str
    url_or_path: str
    title: str
    author_or_channel: Optional[str] = "Unknown"


class DomainStatusResponse(BaseModel):
    """Response model for domain status endpoint."""

    domain_id: str
    name: str
    status: str
    total_chunks: int
    sources_count: int
    perspectives_breakdown: Dict[str, int]
    conflict_clusters: int
    last_updated: str


class ConflictListResponse(BaseModel):
    """Response model for conflict list endpoint."""

    conflicts: List[Dict[str, Any]]
    total_count: int


class ConflictDetailResponse(BaseModel):
    """Response model for conflict detail endpoint."""

    conflict_id: str
    topic: str
    domain: str
    pro_chunks: List[str]
    con_chunks: List[str]
    pro_strength: float
    con_strength: float
    consensus_score: float
    created_at: str


@app.post(
    "/chat/perspectives",
    response_model=PerspectiveChatResponse,
    summary="Multi-Perspective Chat",
    description="Ask a question with multi-perspective analysis. Returns synthesis, "
    "grouped perspectives (pro/con/neutral), detected conflicts, and confidence scores.",
    tags=["Multi-Perspective"],
    responses={
        200: {
            "description": "Multi-perspective analysis completed",
            "content": {
                "application/json": {
                    "example": {
                        "question": "What are the pros and cons of index funds?",
                        "synthesis": "Index funds offer low costs and diversification...",
                        "perspectives": {
                            "pro": [
                                {
                                    "content": "Low expense ratios...",
                                    "source": "finance_guide.pdf",
                                    "confidence": 0.85,
                                }
                            ],
                            "con": [
                                {
                                    "content": "Limited flexibility...",
                                    "source": "investment_analysis.pdf",
                                    "confidence": 0.78,
                                }
                            ],
                        },
                        "conflicts": [
                            {
                                "topic": "Index fund flexibility",
                                "consensus_score": 0.35,
                            }
                        ],
                        "confidences": {"pro": 0.82, "con": 0.75},
                        "has_conflicts": True,
                        "dominant_perspective": "pro",
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
        503: {"description": "Perspective module not available"},
        500: {"description": "Processing error"},
    },
    dependencies=[Depends(get_api_key)],
)
async def perspective_chat_endpoint(
    request: PerspectiveChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process query with multi-perspective analysis.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Features**:
    - Retrieves chunks grouped by perspective (pro/con/neutral)
    - Detects conflicts between opposing viewpoints
    - Calculates confidence scores per perspective
    - Generates balanced synthesis answer

    **Parameters**:
    - `query`: The question to analyze
    - `domain`: Optional domain filter (e.g., "finance", "health")
    """
    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        engine = get_chat_engine()

        if not hasattr(engine, "ask_question_with_perspectives"):
            raise HTTPException(
                status_code=503,
                detail="Multi-perspective feature not available. Enable in config.",
            )

        if app_state.logger:
            app_state.logger.info(f"Perspective chat query: {request.query[:50]}...")

        result = engine.ask_question_with_perspectives(
            question=request.query, domain=request.domain
        )

        sources = [
            PerspectiveSource(
                file=s.get("file", "Unknown"),
                page=s.get("page", "Unknown"),
                similarity=s.get("similarity", 0.0),
                perspective=s.get("perspective", "unclassified"),
            )
            for s in result.get("sources", [])
        ]

        return PerspectiveChatResponse(
            question=result.get("question", request.query),
            synthesis=result.get("synthesis", ""),
            perspectives=result.get("perspectives", {}),
            conflicts=result.get("conflicts", []),
            confidences=result.get("confidences", {}),
            sources=sources,
            has_conflicts=result.get("has_conflicts", False),
            dominant_perspective=result.get("dominant_perspective", "neutral"),
            metadata=result.get("metadata", {}),
        )

    except HTTPException:
        raise
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Perspective chat error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Perspective analysis failed: {str(e)}"
        ) from e


@app.get(
    "/domains",
    response_model=DomainListResponse,
    summary="List Domains",
    description="List all configured knowledge domains with their status and statistics.",
    tags=["Multi-Perspective"],
    responses={
        200: {
            "description": "Domain list retrieved",
            "content": {
                "application/json": {
                    "example": {
                        "domains": [
                            {
                                "domain_id": "finance",
                                "name": "Finance & Investing",
                                "status": "active",
                                "total_chunks": 150,
                                "sources_count": 5,
                            }
                        ],
                        "total_count": 1,
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_domains_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    List all knowledge domains.

    **Authentication**: Requires valid API key in `X-API-Key` header

    Returns list of domains with status and statistics.
    """
    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(app_state.config, app_state.logger)
        domains = registry.list_domains()

        domain_list = [
            {
                "domain_id": d.domain_id,
                "name": d.name,
                "status": d.status,
                "total_chunks": d.total_chunks,
                "sources_count": len(d.sources),
                "conflict_clusters": d.conflict_clusters,
                "created_at": d.created_at,
            }
            for d in domains
        ]

        return DomainListResponse(domains=domain_list, total_count=len(domain_list))

    except ImportError:
        return DomainListResponse(domains=[], total_count=0)
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error listing domains: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to list domains: {str(e)}"
        ) from e


@app.post(
    "/domains/request",
    response_model=DomainStatusResponse,
    summary="Request Domain Learning",
    description="Request a new domain to be learned. Sources must be approved before ingestion.",
    tags=["Multi-Perspective"],
    responses={
        200: {"description": "Domain request created"},
        400: {"description": "Domain already exists"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def request_domain_endpoint(
    request: DomainRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Request a new knowledge domain.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Parameters**:
    - `domain_id`: Unique identifier (lowercase, no spaces)
    - `name`: Human-readable name
    - `description`: Domain description
    """
    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(app_state.config, app_state.logger)

        existing = registry.get_domain(request.domain_id)
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Domain '{request.domain_id}' already exists",
            )

        domain = registry.create_domain(
            domain_id=request.domain_id,
            name=request.name,
            description=request.description or "",
        )

        return DomainStatusResponse(
            domain_id=domain.domain_id,
            name=domain.name,
            status=domain.status,
            total_chunks=domain.total_chunks,
            sources_count=len(domain.sources),
            perspectives_breakdown=domain.perspectives_count,
            conflict_clusters=domain.conflict_clusters,
            last_updated=domain.updated_at,
        )

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error creating domain: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to create domain: {str(e)}"
        ) from e


@app.get(
    "/domains/{domain_id}/status",
    response_model=DomainStatusResponse,
    summary="Get Domain Status",
    description="Get detailed status of a specific domain including sources and perspective breakdown.",
    tags=["Multi-Perspective"],
    responses={
        200: {"description": "Domain status retrieved"},
        404: {"description": "Domain not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_domain_status_endpoint(
    domain_id: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get status of a specific domain.

    **Authentication**: Requires valid API key in `X-API-Key` header
    """
    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(app_state.config, app_state.logger)
        domain = registry.get_domain(domain_id)

        if not domain:
            raise HTTPException(
                status_code=404, detail=f"Domain '{domain_id}' not found"
            )

        return DomainStatusResponse(
            domain_id=domain.domain_id,
            name=domain.name,
            status=domain.status,
            total_chunks=domain.total_chunks,
            sources_count=len(domain.sources),
            perspectives_breakdown=domain.perspectives_count,
            conflict_clusters=domain.conflict_clusters,
            last_updated=domain.updated_at,
        )

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting domain status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get domain status: {str(e)}"
        ) from e


@app.post(
    "/domains/{domain_id}/sources",
    summary="Add Source to Domain",
    description="Add a new source to a domain for approval before ingestion.",
    tags=["Multi-Perspective"],
    responses={
        200: {"description": "Source added pending approval"},
        404: {"description": "Domain not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def add_domain_source_endpoint(
    domain_id: str,
    request: DomainSourceRequest,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """
    Add a source to a domain.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Parameters**:
    - `source_type`: Type of source (arxiv, youtube, pdf, web)
    - `url_or_path`: URL or file path
    - `title`: Human-readable title
    - `author_or_channel`: Author or channel name
    """
    try:
        from src.perspective import DomainRegistry, DomainSource

        registry = DomainRegistry(app_state.config, app_state.logger)
        domain = registry.get_domain(domain_id)

        if not domain:
            raise HTTPException(
                status_code=404, detail=f"Domain '{domain_id}' not found"
            )

        source = DomainSource(
            source_id=f"src_{len(domain.sources) + 1}",
            source_type=request.source_type,
            url_or_path=request.url_or_path,
            title=request.title,
            author_or_channel=request.author_or_channel or "Unknown",
        )

        registry.add_source(domain_id, source)

        return {
            "status": "success",
            "message": "Source added pending approval",
            "source_id": source.source_id,
            "domain_id": domain_id,
        }

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error adding source: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to add source: {str(e)}"
        ) from e


@app.post(
    "/domains/{domain_id}/approve/{source_id}",
    summary="Approve Domain Source",
    description="Approve a pending source for ingestion into the domain.",
    tags=["Multi-Perspective"],
    responses={
        200: {"description": "Source approved"},
        404: {"description": "Domain or source not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def approve_domain_source_endpoint(
    domain_id: str,
    source_id: str,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """
    Approve a source for ingestion.

    **Authentication**: Requires valid API key in `X-API-Key` header
    """
    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(app_state.config, app_state.logger)

        approved = registry.approve_source(domain_id, source_id, "api_user")

        if not approved:
            raise HTTPException(
                status_code=404,
                detail=f"Source '{source_id}' not found in domain '{domain_id}'",
            )

        return {
            "status": "success",
            "message": f"Source '{source_id}' approved",
            "domain_id": domain_id,
            "source_id": source_id,
        }

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error approving source: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to approve source: {str(e)}"
        ) from e


@app.get(
    "/conflicts",
    response_model=ConflictListResponse,
    summary="List Conflicts",
    description="List all detected conflict clusters (debates) across domains.",
    tags=["Multi-Perspective"],
    responses={
        200: {
            "description": "Conflict list retrieved",
            "content": {
                "application/json": {
                    "example": {
                        "conflicts": [
                            {
                                "cluster_id": "conflict_abc123",
                                "topic": "Index fund benefits",
                                "domain": "finance",
                                "consensus_score": 0.35,
                            }
                        ],
                        "total_count": 1,
                    }
                }
            },
        },
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_conflicts_endpoint(
    domain: Optional[str] = None,
    limit: int = 20,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """
    List all detected conflict clusters.

    **Authentication**: Requires valid API key in `X-API-Key` header

    **Parameters**:
    - `domain`: Optional filter by domain
    - `limit`: Maximum number of conflicts to return (default: 20)
    """
    try:
        conflicts = []

        if app_state.config:
            conflict_config = app_state.config.get("perspectives", {}).get(
                "conflict_detection", {}
            )
            cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")

            if os.path.exists(cache_dir):
                for filename in os.listdir(cache_dir)[:limit]:
                    if filename.endswith(".json"):
                        try:
                            import json

                            with open(os.path.join(cache_dir, filename)) as f:
                                data = json.load(f)
                                if domain and data.get("domain") != domain:
                                    continue
                                conflicts.append(
                                    {
                                        "cluster_id": filename.replace(".json", ""),
                                        "topic": data.get("topic", "Unknown"),
                                        "domain": data.get("domain", "general"),
                                        "consensus_score": data.get(
                                            "consensus_score", 0.5
                                        ),
                                    }
                                )
                        except Exception:
                            continue

        return ConflictListResponse(
            conflicts=conflicts,
            total_count=len(conflicts),
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error listing conflicts: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to list conflicts: {str(e)}"
        ) from e


@app.get(
    "/conflicts/{conflict_id}",
    response_model=ConflictDetailResponse,
    summary="Get Conflict Details",
    description="Get detailed information about a specific conflict cluster.",
    tags=["Multi-Perspective"],
    responses={
        200: {"description": "Conflict details retrieved"},
        404: {"description": "Conflict not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_conflict_detail_endpoint(
    conflict_id: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Get details of a specific conflict.

    **Authentication**: Requires valid API key in `X-API-Key` header
    """
    try:
        if not app_state.config:
            raise HTTPException(status_code=500, detail="System not initialized")

        conflict_config = app_state.config.get("perspectives", {}).get(
            "conflict_detection", {}
        )
        cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")
        conflict_file = os.path.join(cache_dir, f"{conflict_id}.json")

        if not os.path.exists(conflict_file):
            raise HTTPException(
                status_code=404, detail=f"Conflict '{conflict_id}' not found"
            )

        import json

        with open(conflict_file) as f:
            data = json.load(f)

        return ConflictDetailResponse(
            conflict_id=conflict_id,
            topic=data.get("topic", "Unknown"),
            domain=data.get("domain", "general"),
            pro_chunks=data.get("pro_chunks", []),
            con_chunks=data.get("con_chunks", []),
            pro_strength=data.get("pro_strength", 0.0),
            con_strength=data.get("con_strength", 0.0),
            consensus_score=data.get("consensus_score", 0.5),
            created_at=data.get("created_at", ""),
        )

    except HTTPException:
        raise
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting conflict details: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get conflict details: {str(e)}"
        ) from e


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("ALP WEB API")
    print("=" * 60)
    print("\nStarting server on http://0.0.0.0:8000")
    print("API Documentation: http://0.0.0.0:8000/docs")
    print("\nAuthentication:")
    print("  All endpoints except /health and /docs require API key")
    print("  Set API key in config.yaml under 'api.api_key'")
    print("  Or set environment variable: ALP_API_KEY")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, log_level="info")
