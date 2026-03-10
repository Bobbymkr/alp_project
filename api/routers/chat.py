"""
Chat API Router
Chat and batch chat endpoints.
"""

import time
import asyncio
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException

from api.models.chat import (
    ChatRequest,
    ChatResponse,
    BatchChatRequest,
    BatchChatResponse,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_chat_engine, get_logger

router = APIRouter(tags=["Chat"])

chat_available = True


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask Question",
    description="Ask a question using RAG (Retrieval-Augmented Generation) pipeline. "
    "The system retrieves relevant document chunks and generates an answer with source citations.",
    responses={
        200: {"description": "Question answered successfully"},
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
    """
    logger = get_logger()

    if logger:
        logger.info(f"Received chat query: {request.query[:50]}...")

    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        engine = get_chat_engine()

        # Ensure ChromaDB is connected before retrieving
        if hasattr(engine, "retriever") and engine.retriever:
            chromadb_client = getattr(engine.retriever, "chroma_client", None)
            collection = getattr(engine.retriever, "collection", None)
            if chromadb_client and collection:
                # Already initialized
                pass
            else:
                # Re-initialize ChromaDB connection
                logger.info("Re-initializing ChromaDB connection for chat...")
                if hasattr(engine, "_initialize_chromadb"):
                    engine._initialize_chromadb()

        chunks = engine.retrieve_context(request.query)

        if not chunks:
            if logger:
                logger.warning("No relevant context found for query")
            return ChatResponse(
                question=request.query,
                answer="I don't have enough information in my knowledge base to answer this question. "
                "Please try a different question or add more documents.",
                sources=None,
                metadata={"chunks_found": 0},
            )

        context = engine.format_context(chunks)
        prompt = engine.build_prompt(request.query, context)

        if hasattr(engine, "generate_answer_async"):
            answer = await engine.generate_answer_async(prompt)
        else:
            answer = engine.generate_answer(prompt)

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
            logger.info("Answered query successfully")

        return ChatResponse(
            question=request.query,
            answer=answer,
            sources=sources,
            metadata={
                "chunks_used": len(chunks),
                "retrieval_time": (
                    engine.last_retrieval_time
                    if hasattr(engine, "last_retrieval_time")
                    else None
                ),
                "generation_time": (
                    engine.last_generation_time
                    if hasattr(engine, "last_generation_time")
                    else None
                ),
            },
        )

    except Exception as e:
        if logger:
            logger.error(f"Error processing chat query: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error processing query: {str(e)}"
        ) from e


@router.post(
    "/chat/batch",
    response_model=BatchChatResponse,
    summary="Batch Chat Queries",
    description="Process multiple chat queries in a single request.",
    responses={
        200: {"description": "Batch query processed successfully"},
        401: {"description": "Invalid or missing API key"},
        503: {"description": "Chat module not available"},
        500: {"description": "Processing error"},
    },
    dependencies=[Depends(get_api_key)],
)
async def batch_chat_endpoint(
    request: BatchChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process multiple chat queries in parallel.
    """
    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    logger = get_logger()
    start_time = time.time()
    results = []
    successful_queries = 0

    max_parallel = min(10, len(request.queries))
    semaphore = asyncio.Semaphore(max_parallel)

    async def process_query(query):
        async with semaphore:
            try:
                if logger:
                    logger.debug(f"Processing query: {query[:50]}...")

                engine = get_chat_engine()
                chunks = engine.retrieve_context(query)

                if not chunks:
                    if logger:
                        logger.warning("No relevant context found for query")
                    return ChatResponse(
                        question=query,
                        answer="I don't have enough information in my knowledge base to answer this question.",
                        sources=None,
                        metadata={"chunks_found": 0},
                    )

                context = engine.format_context(chunks)
                prompt = engine.build_prompt(query, context)

                if hasattr(engine, "generate_answer_async"):
                    answer = await engine.generate_answer_async(prompt)
                else:
                    answer = engine.generate_answer(prompt)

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

                return ChatResponse(
                    question=query,
                    answer=answer,
                    sources=sources,
                    metadata={
                        "chunks_used": len(chunks),
                        "retrieval_time": (
                            engine.last_retrieval_time
                            if hasattr(engine, "last_retrieval_time")
                            else None
                        ),
                        "generation_time": (
                            engine.last_generation_time
                            if hasattr(engine, "last_generation_time")
                            else None
                        ),
                    },
                )

            except Exception as e:
                if logger:
                    logger.error(f"Error processing query '{query[:50]}...': {e}")
                return ChatResponse(
                    question=query,
                    answer=f"Error processing query: {str(e)}",
                    sources=None,
                    metadata={"error": str(e)},
                )

    tasks = [process_query(query) for query in request.queries]
    results = await asyncio.gather(*tasks)

    successful_queries = sum(
        1 for result in results if "error" not in (result.metadata or {})
    )

    processing_time = time.time() - start_time

    if logger:
        logger.info(
            f"Batch chat completed: {successful_queries}/{len(request.queries)} "
            f"queries successful in {processing_time:.2f}s"
        )

    return BatchChatResponse(
        results=results,
        total_queries=len(request.queries),
        successful_queries=successful_queries,
        processing_time=processing_time,
    )
