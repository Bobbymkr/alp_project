"""
Ingest API Router
Document ingestion endpoints.
"""

import hashlib
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from api.models.ingest import (
    IngestRequest,
    IngestResponse,
    UniversalIngestRequest,
    UniversalIngestResponse,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_config, get_logger

router = APIRouter(tags=["Documents"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Ingest Documents",
    description="Process and ingest PDF documents into the vector database.",
    responses={
        200: {"description": "Documents ingested successfully"},
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Ingestion failed"},
    },
    dependencies=[Depends(get_api_key)],
)
async def ingest_endpoint(
    request: IngestRequest = None, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process PDF documents through ingestion pipeline:
    1. Extract text from PDF files in configured directory
    2. Split text into semantic chunks
    3. Generate embeddings for each chunk
    4. Store in vector database for retrieval
    """
    config = get_config()
    logger = get_logger()

    try:
        from src.ingest import IngestionOrchestrator

        ingest_orchestrator = IngestionOrchestrator(config, logger)

        start_time = time.time()

        result = ingest_orchestrator.process_directory(
            request.directory if request else None
        )

        processing_time = time.time() - start_time

        if logger:
            logger.info(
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
        if logger:
            logger.error(f"API ingestion failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Ingestion failed: {str(e)}"
        ) from e


@router.post(
    "/ingest_media",
    response_model=UniversalIngestResponse,
    summary="Universal Media Ingestion",
    description="Ingest any media source: YouTube videos, audio files, or PDFs.",
    responses={
        200: {"description": "Media ingested successfully"},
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
    Universal media ingestion endpoint.

    Auto-detects and processes any media source:
    - YouTube URLs: Downloads audio and transcribes to text
    - Audio files (MP3, WAV, M4A, etc.): Transcribes speech to text
    - Video files (MP4, AVI, MKV, etc.): Extracts and transcribes audio
    - PDF files: Extracts text with optional layout preservation (vision mode)
    """
    config = get_config()
    logger = get_logger()

    try:
        from src.ingest import TextChunker, UniversalLoader
        from src.ingest import ChromaDBManager, EmbeddingGenerator

        if not config.get("features", {}).get("universal_ingestion", True):
            raise HTTPException(
                status_code=400,
                detail="Universal ingestion is disabled in configuration",
            )

        universal_loader = UniversalLoader(config, logger)

        if not universal_loader.is_source_supported(request.source):
            raise HTTPException(
                status_code=400,
                detail=f"Source type not supported or required dependencies not installed: {request.source}",
            )

        start_time = time.time()

        logger.info(f"Processing media source: {request.source}")

        raw_text = universal_loader.load(request.source, use_vision=request.use_vision)

        if raw_text is None:
            raise HTTPException(
                status_code=500, detail="Failed to extract text from media source"
            )

        text_chunker = TextChunker(config, logger)
        chunks = text_chunker.chunk_text(raw_text, {"source": request.source})

        if not chunks:
            raise HTTPException(
                status_code=500, detail="No chunks created from media content"
            )

        embedding_generator = EmbeddingGenerator(config, logger)
        chroma_manager = ChromaDBManager(config, logger)

        metadata = {"source": request.source}
        if request.topic:
            metadata["topic"] = request.topic

        stored_count = 0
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
                logger.warning(f"Failed to store chunk: {chunk_error}")
                continue

        processing_time = time.time() - start_time

        source_type = "unknown"
        if "youtube" in request.source.lower():
            source_type = "youtube"
        elif request.source.lower().endswith(".pdf"):
            source_type = "pdf"
        elif any(ext in request.source.lower() for ext in [".mp3", ".wav", ".m4a"]):
            source_type = "audio"
        elif any(ext in request.source.lower() for ext in [".mp4", ".avi", ".mkv"]):
            source_type = "video"

        if logger:
            logger.info(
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
        if logger:
            logger.error(f"Universal media ingestion failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Media ingestion failed: {str(e)}"
        ) from e
