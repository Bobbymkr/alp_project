"""
Ingest API Router
Document ingestion endpoints.
"""

import hashlib
import re
import time
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from api.models.ingest import (
    IngestRequest,
    IngestResponse,
    UniversalIngestRequest,
    UniversalIngestResponse,
    CourseIngestRequest,
    CourseIngestResponse,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_config, get_logger

router = APIRouter(tags=["Documents"])


def _extract_concepts_from_text(text: str, max_concepts: int = 5) -> list:
    """Extract key concepts from text using simple NLP."""
    words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
    stop_words = {
        "that",
        "this",
        "with",
        "from",
        "have",
        "been",
        "were",
        "they",
        "their",
        "what",
        "when",
        "where",
        "which",
        "who",
        "will",
        "would",
        "could",
        "should",
        "there",
        "these",
        "those",
        "than",
        "then",
        "just",
        "also",
        "only",
        "such",
        "into",
        "over",
        "after",
        "about",
        "more",
        "some",
        "most",
        "other",
        "some",
        "any",
        "all",
        "each",
        "every",
    }
    filtered_words = [w for w in words if w not in stop_words]
    word_counts = Counter(filtered_words)
    return [
        word for word, count in word_counts.most_common(max_concepts) if count >= 1
    ][:max_concepts]


def _add_concepts_to_kg(text: str, source_file: str, logger) -> None:
    """Add extracted concepts to Knowledge Graph for visualization."""
    try:
        from src.learning.graph_networkx import GraphNetworkX
        from src.learning.knowledge_graph import Node, Edge
        from api.core.state import app_state

        concepts = _extract_concepts_from_text(text, max_concepts=5)
        if not concepts:
            logger.debug(f"No concepts extracted from {source_file}")
            return

        # Get or create KG provider
        kg = getattr(app_state, "kg_provider", None)
        if not kg:
            # Get config for KG initialization
            config = {}
            if app_state.config:
                config = app_state.config
            elif app_state.config is None:
                # Try to load config
                try:
                    from src.utils import load_config

                    config = load_config()
                except Exception:
                    pass

            kg = GraphNetworkX(config, logger)
            kg.connect()
            app_state.kg_provider = kg
            logger.info("Created new KG provider in ingest")

        source_id = f"{Path(source_file).stem}"

        # Add source document node
        doc_node = Node(
            id=source_id,
            label=Path(source_file).name,
            type="Document",
            properties={"source": source_file},
        )
        kg.add_node(doc_node)

        # Add concept nodes and edges
        for concept in concepts:
            concept_id = concept.lower().replace(" ", "_")
            concept_node = Node(
                id=concept_id,
                label=concept.title(),
                type="Concept",
                properties={"source": source_file},
            )
            kg.add_node(concept_node)

            edge = Edge(
                source_id=concept_id,
                target_id=source_id,
                relationship="CONTAINS",
                properties={"source": source_file},
            )
            kg.add_edge(edge)

        # Save to disk so the graph persists
        try:
            kg.disconnect()
            # Reconnect to keep the KG provider usable for future additions
            kg.connect()
            logger.debug(f"Added {len(concepts)} concepts to Knowledge Graph and saved")
        except Exception as save_error:
            logger.warning(f"Failed to save KG to disk: {save_error}")

    except Exception as e:
        logger.warning(f"Could not add to Knowledge Graph: {e}")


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

        # Add concepts to Knowledge Graph for visualization
        try:
            combined_text = " ".join(
                c.page_content if hasattr(c, "page_content") else str(c) for c in chunks
            )
            _add_concepts_to_kg(combined_text, request.source, logger)
        except Exception as kg_error:
            logger.warning(f"Knowledge Graph extraction error: {kg_error}")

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


@router.post(
    "/ingest_course",
    response_model=CourseIngestResponse,
    summary="Ingest Structured Course",
    description="Ingest a YouTube playlist, Coursera course, or local ZIP containing video lectures.",
    dependencies=[Depends(get_api_key)],
)
async def ingest_course_endpoint(
    request: CourseIngestRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    config = get_config()
    logger = get_logger()

    try:
        from src.ingestion.course_loader import CourseLoader
        from src.ingest import TextChunker, ChromaDBManager, EmbeddingGenerator
        from src.retriever.document_tree_builder import DocumentTreeBuilder
        from src.learning.knowledge_graph import KnowledgeGraphProvider
        from src.learning.source_manager import SourceManager

        start_time = time.time()
        logger.info(
            f"Starting course ingestion for '{request.course_name}' via {request.source_type}"
        )

        course_loader = CourseLoader(config)
        blocks = []

        if request.source_type == "youtube":
            blocks = course_loader.ingest_youtube_playlist(request.source)
        elif request.source_type == "coursera":
            if not request.cookies_path:
                raise HTTPException(
                    400, "cookies_path is required for coursera ingestion"
                )
            blocks = course_loader.ingest_coursera(request.source, request.cookies_path)
        elif request.source_type == "zip":
            blocks = course_loader.ingest_zip(request.source, request.course_name)
        else:
            raise HTTPException(400, f"Unsupported source_type: {request.source_type}")

        if not blocks:
            raise HTTPException(500, "No valid content extracted from course source.")

        # Group blocks by video
        videos_data = {}
        for block in blocks:
            v_name = block["metadata"].get("video_name", "unknown_video")
            if v_name not in videos_data:
                videos_data[v_name] = []
            videos_data[v_name].append(block)

        text_chunker = TextChunker(config, logger)
        embedding_generator = EmbeddingGenerator(config, logger)
        chroma_manager = ChromaDBManager(config, logger)
        source_manager = SourceManager(config, logger)

        kg_config = config.get("knowledge_graph", {})
        if kg_config.get("provider", "networkx") == "neo4j":
            from src.learning.graph_neo4j import GraphNeo4j

            kg_provider = GraphNeo4j(config, logger)
        else:
            from src.learning.graph_networkx import GraphNetworkX

            kg_provider = GraphNetworkX(config, logger)

        if not kg_provider.is_connected():
            kg_provider.connect()

        tree_builder = DocumentTreeBuilder(kg_provider, logger)

        stored_chunks = 0
        total_videos = len(videos_data)

        # Process each video
        for video_name, video_blocks in videos_data.items():
            # Track source
            source_manager.track_source(video_name, collection_id=request.course_name)
            file_hash = hashlib.sha256(video_name.encode()).hexdigest()

            video_chunks = []
            for block in video_blocks:
                # Text chunking
                chunks = text_chunker.chunk_text(
                    block.get("text", ""), block.get("metadata", {})
                )
                video_chunks.extend(chunks)

            if not video_chunks:
                continue

            # Generate Embeddings & Store in ChromaDB
            for chunk in video_chunks:
                try:
                    embedding = embedding_generator.generate_embeddings([chunk])
                    if embedding:
                        chroma_manager.add_documents(
                            [chunk], embedding, file_hash, chunk.metadata
                        )
                        stored_chunks += 1
                except Exception as e:
                    logger.warning(f"Failed to embed chunk for {video_name}: {e}")

            # Build Graph Tree
            # Convert chunks to dict representation for tree builder
            dict_chunks = [
                {"text": c.text, "metadata": c.metadata} for c in video_chunks
            ]
            tree_builder.build_tree(dict_chunks, source_file=video_name)

        if kg_provider.is_connected():
            kg_provider.close()

        processing_time = time.time() - start_time
        logger.info(f"Course ingestion completed: {stored_chunks} chunks stored.")

        return CourseIngestResponse(
            status="success",
            course_name=request.course_name,
            total_videos=total_videos,
            chunks_created=stored_chunks,
            processing_time=processing_time,
            errors=[],
        )

    except HTTPException:
        raise
    except Exception as e:
        if logger:
            logger.error(f"Course ingestion failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Course ingestion failed: {str(e)}"
        ) from e
