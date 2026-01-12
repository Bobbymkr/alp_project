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
from typing import Optional, Dict, Any

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI, HTTPException, status, Depends, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
import logging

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

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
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


@app.post("/ingest")
async def ingest_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Trigger document ingestion.

    Requires API key authentication.
    Currently placeholder for future implementation.

    Raises:
        HTTPException: Not implemented yet
    """
    raise HTTPException(
        status_code=501, detail="Ingestion endpoint not implemented yet"
    )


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
