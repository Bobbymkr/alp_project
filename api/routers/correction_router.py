"""
Correction Router API Endpoints.

Provides REST endpoints for recording user queries, flagging facts
as incorrect, and confirming LLM-generated inferences.

Author: Marcus (Knowledge Systems Engineer)
Phase: 7 — User Interaction & Continuous Learning
"""

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from src.learning.correction_handler import CorrectionHandler
from src.learning.user_interaction_tracker import UserInteractionTracker
from src.learning.knowledge_graph import KnowledgeGraphProvider
try:
    from src.learning.graph_neo4j import GraphNeo4j
    from src.learning.graph_networkx import GraphNetworkX
except ImportError:
    pass


# Instantiate router
router = APIRouter(prefix="/api/feedback", tags=["User Feedback"])


# ──────────────────────────────────────────────
# Pydantic Models for Validation
# ──────────────────────────────────────────────

class QueryRecordRequest(BaseModel):
    query: str
    topic: str = ""
    domain: str = "global"
    success: bool = True


class CorrectionRequest(BaseModel):
    fact_id: str
    reason: str


class ConfirmRequest(BaseModel):
    fact_id: str


# ──────────────────────────────────────────────
# Dependencies
# ──────────────────────────────────────────────

def get_config(request: Request) -> Dict[str, Any]:
    return request.app.state.config


def get_logger() -> logging.Logger:
    return logging.getLogger("feedback_router")


def get_kg_provider(config: Dict[str, Any], logger: logging.Logger) -> KnowledgeGraphProvider:
    kg_config = config.get("knowledge_graph", {})
    provider_type = kg_config.get("provider", "networkx")
    
    try:
        if provider_type == "neo4j":
            return GraphNeo4j(config, logger)
        return GraphNetworkX(config, logger)
    except Exception as e:
        logger.error(f"Failed to initialize KG provider: {e}")
        return GraphNetworkX(config, logger)


def get_feedback_services(
    config: Dict[str, Any] = Depends(get_config),
    logger: logging.Logger = Depends(get_logger)
) -> Dict[str, Any]:
    """Dependency injection for tracking and correction."""
    kg = get_kg_provider(config, logger)
    
    tracker = UserInteractionTracker(config, logger)
    handler = CorrectionHandler(kg, logger)
    
    return {
        "tracker": tracker,
        "handler": handler
    }


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@router.post("/query-log")
async def record_user_query(
    req: QueryRecordRequest,
    services: Dict[str, Any] = Depends(get_feedback_services)
):
    """
    Log a user query to the SQLite telemetry database to guide
    future autonomous learning priorities.
    """
    tracker: UserInteractionTracker = services["tracker"]
    
    try:
        tracker.record_query(
            query=req.query,
            topic=req.topic if req.topic else None,
            domain=req.domain,
            success=req.success
        )
        return {"status": "success", "message": "Query logged for autonomous re-prioritization."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log query: {str(e)}")


@router.get("/topics/priorities", response_model=List[str])
async def get_priority_topics(
    services: Dict[str, Any] = Depends(get_feedback_services)
):
    """Retrieve hot topics the agent should focus on based on user interest."""
    tracker: UserInteractionTracker = services["tracker"]
    try:
        return tracker.get_priority_topics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch priorities: {str(e)}")


@router.post("/correction")
async def submit_correction(
    req: CorrectionRequest,
    services: Dict[str, Any] = Depends(get_feedback_services)
):
    """
    Soft-delete a discarded fact from the graph and cascade doubt 
    flags to dependent inferences.
    """
    handler: CorrectionHandler = services["handler"]
    
    success = handler.mark_fact_incorrect(req.fact_id, req.reason)
    if success:
        return {"status": "success", "message": f"Fact {req.fact_id} discarded and dependents flagged."}
    else:
        raise HTTPException(status_code=400, detail="Failed to apply correction.")


@router.post("/confirm")
async def confirm_inference(
    req: ConfirmRequest,
    services: Dict[str, Any] = Depends(get_feedback_services)
):
    """
    Let the user boost confidence on an AI-generated inference.
    """
    handler: CorrectionHandler = services["handler"]
    
    success = handler.confirm_inference(req.fact_id)
    if success:
        return {"status": "success", "message": f"Inference {req.fact_id} confirmed."}
    else:
        raise HTTPException(status_code=400, detail="Failed to confirm inference.")
