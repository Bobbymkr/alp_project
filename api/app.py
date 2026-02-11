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
from contextlib import asynccontextmanager
from logging import Logger
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import uvicorn
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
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
        chunks = text_chunker.create_chunks([(raw_text, 1)], request.source)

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
        for chunk in chunks:
            try:
                chunk_metadata = {**chunk.metadata, **metadata}
                embedding = embedding_generator.generate_embeddings(
                    [chunk.page_content]
                )

                if embedding:
                    chroma_manager.add_documents(
                        [chunk.page_content], [chunk_metadata], [embedding[0]]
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
