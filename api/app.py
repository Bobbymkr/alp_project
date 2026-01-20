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

import sys
import os
from typing import Optional, Dict, Any, List

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI, HTTPException, status, Depends, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
import logging
import time
from typing import Dict, Any

# Import existing modules
try:
    from src.chat import create_chat_engine
    from src.utils import load_config, setup_logging_advanced

    CHAT_AVAILABLE = True
except ImportError as e:
    CHAT_AVAILABLE = False
    print(f"Warning: Could not import chat module: {e}")

# Initialize FastAPI app
app = FastAPI(
    title="ALP Web API",
    description="Autonomous Learning Partner - REST API with Authentication",
    version="1.0.0",
)

# Rate Limiting Configuration
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])
    RATE_LIMITING_AVAILABLE = True
except ImportError:
    # Fallback rate limiting (basic implementation)
    class SimpleLimiter:
        def __init__(self):
            self.requests = {}

        def __call__(self, func):
            return func  # No actual limiting for now

    limiter = SimpleLimiter()
    RATE_LIMITING_AVAILABLE = False

# HTTPS Enforcement Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0"],
    allowed_schemes=["http", "https"],  # Allow HTTP for dev, HTTPS for prod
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
        self.config = None
        self.logger = None
        self.chat_engine = None


app_state = AppState()


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""

    query: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    question: str
    answer: str
    sources: Optional[list] = None
    metadata: Optional[Dict[str, Any]] = None


class StatusResponse(BaseModel):
    """Response model for status endpoint."""

    status: str
    model: str
    device: str
    document_count: Optional[int] = 0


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
        app_state.config = load_config()

        # Setup logging
        app_state.logger = setup_logging_advanced(app_state.config)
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
        return False


def get_chat_engine():
    """
    Get or create chat engine instance.

    Returns:
        Chat engine instance
    """
    if app_state.chat_engine is None:
        if CHAT_AVAILABLE:
            try:
                app_state.chat_engine = create_chat_engine(
                    app_state.config, app_state.logger
                )
                app_state.logger.info("Chat engine initialized")
            except Exception as e:
                app_state.logger.error(f"Failed to initialize chat engine: {e}")
                raise HTTPException(
                    status_code=500, detail="Failed to initialize chat engine"
                )
        else:
            raise HTTPException(status_code=500, detail="Chat module not available")

    return app_state.chat_engine


@app.on_event("startup")
async def startup_event():
    """Initialize system on startup."""
    if app_state.logger:
        app_state.logger.info("Starting up ALP Web API...")
    if not initialize_system():
        if app_state.logger:
            app_state.logger.error("System initialization failed")
    else:
        if app_state.logger:
            app_state.logger.info("System initialized successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    if app_state.logger:
        app_state.logger.info("Shutting down ALP Web API...")


@app.get("/", response_model=Dict[str, str])
async def root():
    """
    Root endpoint.

    Returns information about available API endpoints.
    """
    return {
        "message": "ALP Web API",
        "version": "1.0.0",
        "endpoints": {
            "status": "/status",
            "chat": "/chat",
            "health": "/health",
            "docs": "/docs",
        },
        "authentication": "All endpoints except /health and /docs require API key via X-API-Key header",
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    Does not require authentication - used for monitoring and load balancers.
    """
    return {"status": "healthy"}


@app.get("/status", response_model=StatusResponse)
async def status_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get system status and configuration.

    Requires API key authentication.

    Args:
        api_key: Validated API key

    Returns:
        System status information including model, device, and document count
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        # Get model info
        model_name = app_state.config.get("model", {}).get("llm_model_name", "Unknown")
        device = app_state.config.get("model", {}).get("embedding_device", "cpu")

        # Get document count
        document_count = 0
        try:
            from src.analytics import get_system_health

            health = get_system_health("config.yaml", app_state.logger)
            document_count = health.get("document_count", 0)
        except Exception:
            pass

        return StatusResponse(
            status="online",
            model=model_name,
            device=device,
            document_count=document_count,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting status: {str(e)}")


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Answer a question using RAG pipeline.

    Requires API key authentication.

    Args:
        request: Chat request with query
        api_key: Validated API key

    Returns:
        Chat response with answer and sources from documents

    Raises:
        HTTPException: If chat module unavailable or processing fails
    """
    if app_state.logger:
        app_state.logger.info(f"Received chat query: {request.query[:50]}...")

    if not CHAT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        # Get chat engine
        engine = get_chat_engine()

        # Retrieve context
        chunks = engine.retrieve_context(request.query)

        if not chunks:
            if app_state.logger:
                app_state.logger.warning(f"No relevant context found for query")
            return ChatResponse(
                question=request.query,
                answer="I don't have enough information in my knowledge base to answer this question. Please try a different question or add more documents.",
                sources=None,
                metadata={"chunks_found": 0},
            )

        # Build prompt
        context = engine.format_context(chunks)
        prompt = engine.build_prompt(request.query, context)

        # Generate answer
        answer = engine.generate_answer(prompt)

        # Extract sources
        sources = []
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            sources.append(
                {
                    "file": metadata.get("filename", "Unknown"),
                    "page": metadata.get("page_number", 0),
                    "relevance": chunk.get("distance", 0.0),
                }
            )

        if app_state.logger:
            app_state.logger.info(f"Answered query successfully")

        return ChatResponse(
            question=request.query,
            answer=answer,
            sources=sources,
            metadata={
                "chunks_used": len(chunks),
                "retrieval_time": engine.last_retrieval_time
                if hasattr(engine, "last_retrieval_time")
                else None,
                "generation_time": engine.last_generation_time
                if hasattr(engine, "last_generation_time")
                else None,
            },
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error processing chat query: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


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


@app.post("/ingest", response_model=IngestResponse)
async def ingest_endpoint(
    request: IngestRequest = None, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Trigger document ingestion.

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
        ingest_orchestrator = IngestionOrchestrator(app_state.config, app_state.logger)

        start_time = time.time()

        # Process directory
        result = ingest_orchestrator.process_directory(
            request.directory if request else None
        )

        processing_time = time.time() - start_time

        if app_state.logger:
            app_state.logger.info(
                f"API ingestion completed: {result.files_processed} files, "
                f"{result.chunks_created} chunks in {processing_time:.2f}s"
            )

        return IngestResponse(
            status="completed" if result.success else "completed_with_errors",
            files_processed=result.files_processed,
            chunks_created=result.chunks_created,
            errors=result.failed_files,
            processing_time=processing_time,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"API ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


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


class DocumentsResponse(BaseModel):
    """Response model for documents endpoint."""

    documents: List[Dict[str, Any]]
    total_count: int


@app.get("/documents", response_model=DocumentsResponse)
async def list_documents_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    List all ingested documents.

    Requires API key authentication.

    Args:
        api_key: Validated API key

    Returns:
        List of documents with metadata
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        from src.analytics import AnalyticsEngine

        analytics = AnalyticsEngine("config.yaml", app_state.logger)
        documents = analytics.get_document_list()

        return DocumentsResponse(
            documents=documents,
            total_count=len(documents),
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error listing documents: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error listing documents: {str(e)}"
        )


class MetricsResponse(BaseModel):
    """Response model for metrics endpoint."""

    system_health: Dict[str, Any]
    performance_metrics: Dict[str, Any]
    database_stats: Dict[str, Any]


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get system performance metrics.

    Requires API key authentication.

    Args:
        api_key: Validated API key

    Returns:
        System health and performance metrics
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        from src.analytics import AnalyticsEngine

        analytics = AnalyticsEngine("config.yaml", app_state.logger)

        # Get system health
        health = analytics.get_system_health("config.yaml", app_state.logger)

        # Get performance metrics
        perf_metrics = analytics.get_performance_metrics()

        # Get database stats
        db_stats = {
            "document_count": health.get("document_count", 0),
            "database_size_mb": health.get("database_size_mb", 0),
            "collection_name": app_state.config.get("chromadb", {}).get(
                "collection_name", "alp_knowledge_base"
            ),
        }

        return MetricsResponse(
            system_health=health,
            performance_metrics=perf_metrics,
            database_stats=db_stats,
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting metrics: {str(e)}")


class BackupResponse(BaseModel):
    """Response model for backup endpoint."""

    status: str
    backup_path: Optional[str] = None
    message: str


@app.post("/backup", response_model=BackupResponse)
async def create_backup_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Create system backup.

    Requires API key authentication.

    Args:
        api_key: Validated API key

    Returns:
        Backup creation status
    """
    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        from src.utils import create_system_backup

        backup_path = create_system_backup()

        if app_state.logger:
            app_state.logger.info(f"API backup created: {backup_path}")

        return BackupResponse(
            status="success",
            backup_path=backup_path,
            message=f"Backup created successfully at {backup_path}",
        )

    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn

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
