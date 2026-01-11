"""
ALP Web Backend - FastAPI
Version: 1.0 (Week 11 - THE DOORWAY)
Description: Web API for ALP system
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

This module provides a REST API interface for the ALP system,
connecting the React frontend to the core backend logic.
"""

import sys
import os
from typing import Optional, Dict, Any

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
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
    description="Autonomous Learning Partner - REST API",
    version="1.0.0",
)

# VULNERABILITY 4: THE "CORS" ERROR
# Allow React (Laptop) to talk to Server (A100) without errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
config = None
logger = None
chat_engine = None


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


def initialize_system() -> bool:
    """
    Initialize ALP system (load config, logger, chat engine).

    Returns:
        True if initialization successful
    """
    global config, logger, chat_engine

    try:
        # Load configuration
        config = load_config()

        # Setup logging
        logger = setup_logging_advanced(config)
        logger.info("ALP Web API starting...")

        # Get model info
        model_name = config.get("model", {}).get("llm_model_name", "Unknown")
        device = config.get("model", {}).get("embedding_device", "cpu")
        logger.info(f"Model: {model_name}")
        logger.info(f"Device: {device}")

        # Initialize chat engine (lazy loading - on first request)
        chat_engine = None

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
    global chat_engine

    if chat_engine is None:
        if CHAT_AVAILABLE:
            try:
                chat_engine = create_chat_engine(config, logger)
                logger.info("Chat engine initialized")
            except Exception as e:
                logger.error(f"Failed to initialize chat engine: {e}")
                raise HTTPException(
                    status_code=500, detail="Failed to initialize chat engine"
                )
        else:
            raise HTTPException(status_code=500, detail="Chat module not available")

    return chat_engine


@app.on_event("startup")
async def startup_event():
    """Initialize system on startup."""
    logger.info("Starting up ALP Web API...")
    if not initialize_system():
        logger.error("System initialization failed")
    else:
        logger.info("System initialized successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    if logger:
        logger.info("Shutting down ALP Web API...")


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint."""
    return {
        "message": "ALP Web API",
        "version": "1.0.0",
        "endpoints": {"status": "/status", "chat": "/chat", "health": "/health"},
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/status", response_model=StatusResponse)
async def status_endpoint():
    """
    Get system status and configuration.

    VULNERABILITY 3: THE "VERSION CLASH" - Check that config.yaml
    matches loaded model.
    """
    if config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    try:
        # Get model info
        model_name = config.get("model", {}).get("llm_model_name", "Unknown")
        device = config.get("model", {}).get("embedding_device", "cpu")

        # Get document count
        document_count = 0
        try:
            from src.analytics import get_system_health

            health = get_system_health("config.yaml", logger)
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
        if logger:
            logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting status: {str(e)}")


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Answer a question using RAG pipeline.

    This endpoint connects to your existing Chat logic (Week 6).
    It uses the same logic as the CLI interface.

    VULNERABILITY 2: THE "OPEN DOOR" API
    WARNING: This endpoint is not password protected.
    Anyone on the college network could call it.

    For production, add authentication middleware.
    """
    if logger:
        logger.info(f"Received chat query: {request.query[:50]}...")

    if not CHAT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        # Get chat engine
        engine = get_chat_engine()

        # Retrieve context
        chunks = engine.retrieve_context(request.query)

        if not chunks:
            if logger:
                logger.warning(f"No relevant context found for query")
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

        if logger:
            logger.info(f"Answered query successfully")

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
        if logger:
            logger.error(f"Error processing chat query: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.post("/ingest")
async def ingest_endpoint():
    """
    Trigger document ingestion.

    This endpoint would trigger the ingestion pipeline.
    Currently placeholder for future implementation.
    """
    raise HTTPException(
        status_code=501, detail="Ingestion endpoint not implemented yet"
    )


@app.get("/config")
async def get_config_endpoint():
    """
    Get current configuration (sanitized).

    Excludes sensitive information like passwords.
    """
    if config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    # Sanitize config (remove sensitive info)
    safe_config = {
        "model": config.get("model", {}),
        "text_processing": config.get("text_processing", {}),
        "rag": config.get("rag", {}),
    }

    return safe_config


if __name__ == "__main__":
    import uvicorn

    print("\n" + "=" * 60)
    print("ALP WEB API")
    print("=" * 60)
    print("\nStarting server on http://0.0.0.0:8000")
    print("Press Ctrl+C to stop\n")

    # VULNERABILITY 2: THE "OPEN DOOR" API
    # WARNING: Server is running on 0.0.0.0 which accepts all connections
    # For production, limit to specific IP or add authentication

    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, log_level="info")
