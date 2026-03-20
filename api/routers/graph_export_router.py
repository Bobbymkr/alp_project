"""
Graph Export Router for ALP.

Provides API endpoints for exporting the entire knowledge graph
structure to the frontend for 3D visualization.

Author: Jordan (Product Engineer)
Phase: 8 — Integration
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from src.learning.knowledge_graph import KnowledgeGraphProvider
from api.core.dependencies import get_chat_engine, get_logger

router = APIRouter(prefix="/api/graph", tags=["graph"])


class GraphExportResponse(BaseModel):
    nodes: list[Dict[str, Any]]
    links: list[Dict[str, Any]]
    connected: bool


@router.get("/export", response_model=GraphExportResponse)
async def export_knowledge_graph(
    chat_engine: Any = Depends(get_chat_engine),
    logger: logging.Logger = Depends(get_logger),
):
    """
    Export the entire knowledge graph (nodes and edges) in a format
    suitable for 3D force-directed graph visualization.
    """
    logger.info("Exporting full knowledge graph for frontend visualization")

    # Safely get kg_provider from retriever, with fallback handling
    kg_provider = None
    try:
        if hasattr(chat_engine, "retriever") and chat_engine.retriever:
            kg_provider = getattr(chat_engine.retriever, "kg_provider", None)

            # If kg_provider is None, try to re-initialize it
            if kg_provider is None:
                logger.info("kg_provider not initialized, attempting to initialize...")
                retriever = chat_engine.retriever
                if hasattr(retriever, "collection") and retriever.collection:
                    retriever.init_graph_retriever()
                    kg_provider = getattr(retriever, "kg_provider", None)
                elif hasattr(retriever, "chroma_client") and retriever.chroma_client:
                    try:
                        collection = retriever.chroma_client.get_collection(
                            retriever.collection_name
                        )
                        retriever.set_collection(collection)
                        kg_provider = getattr(retriever, "kg_provider", None)
                    except Exception as coll_err:
                        logger.warning(f"Could not get collection: {coll_err}")
    except Exception as e:
        logger.warning(f"Could not access retriever.kg_provider: {e}")

    if not kg_provider:
        logger.warning("Graph provider is missing.")
        return GraphExportResponse(nodes=[], links=[], connected=False)

    if not kg_provider.is_connected():
        logger.info(
            "Graph provider not strictly connected in memory, attempting connection..."
        )
        if not kg_provider.connect():
            logger.warning("Failed to connect graph provider.")
            return GraphExportResponse(nodes=[], links=[], connected=False)

    try:
        graph_data = kg_provider.export_graph()
        return GraphExportResponse(
            nodes=graph_data.get("nodes", []),
            links=graph_data.get("links", []),
            connected=True,
        )
    except Exception as e:
        logger.error(f"Failed to export knowledge graph: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export graph data: {str(e)}",
        )
