"""
Learning Router API Endpoints.

Provides REST endpoints to interact with the LangGraph learning agent:
creating goals, fetching status, recommending sources, and processing.

Author: Anika (Lead Backend Engineer)
Phase: 3 — Agent Loop
"""

import logging
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from src.learning.agent_graph import AgentGraph
from src.learning.goal_decomposer import GoalDecomposer


# Instantiate router
router = APIRouter(prefix="/api/learning", tags=["Learning"])

# In-memory storage for goals across identical server instance
# (In production, StateGraph checkpointer + Postgres would handle this)
active_goals: Dict[str, Dict[str, Any]] = {}
agent_instances: Dict[str, AgentGraph] = {}


# ──────────────────────────────────────────────
# Pydantic Models for Validation
# ──────────────────────────────────────────────

class GoalRequest(BaseModel):
    topic: str


class GoalResponse(BaseModel):
    id: str
    topic: str
    status: str
    message: str


class SourceItem(BaseModel):
    filename: str
    content: str
    metadata: Optional[Dict[str, Any]] = None


class ProcessRequest(BaseModel):
    sources: List[SourceItem]


# ──────────────────────────────────────────────
# Dependencies
# ──────────────────────────────────────────────

def get_config(request: Request) -> Dict[str, Any]:
    """Extract configuration state from the app context."""
    return request.app.state.config


def get_logger() -> logging.Logger:
    return logging.getLogger("learning_router")


def get_agent(goal_id: str, config: Dict[str, Any], logger: logging.Logger) -> AgentGraph:
    """Retrieve or create the AgentGraph for this specific goal thread."""
    if goal_id not in agent_instances:
        decomposer = GoalDecomposer(config, logger)
        agent_instances[goal_id] = AgentGraph(config, logger, decomposer)
    return agent_instances[goal_id]


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@router.post("/goals", response_model=GoalResponse)
async def create_learning_goal(
    req: GoalRequest,
    config: Dict[str, Any] = Depends(get_config),
    logger: logging.Logger = Depends(get_logger)
):
    """
    Start a new learning goal. Kicks off the LangGraph orchestrator
    which will decompose the topic and stop at 'await_sources'.
    """
    if not req.topic:
        raise HTTPException(status_code=400, detail="Topic cannot be empty")
        
    goal_id = str(uuid.uuid4())
    logger.info(f"Creating new learning goal {goal_id} for topic: {req.topic}")
    
    agent = get_agent(goal_id, config, logger)
    
    try:
        # Run graph until it hits the await pause
        result = agent.start_learning(goal_id, req.topic)
        
        # Save snapshot
        active_goals[goal_id] = {
            "topic": req.topic,
            "status": "awaiting_sources",
            "state": result
        }
        
        return GoalResponse(
            id=goal_id,
            topic=req.topic,
            status="awaiting_sources",
            message=f"Goal created. Waiting for sources on: {req.topic}"
        )
    except Exception as e:
        logger.error(f"Failed to start learning goal: {e}")
        raise HTTPException(status_code=500, detail="Failed to initialize learning graph")


@router.get("/goals")
async def list_learning_goals():
    """List all currently tracked learning goals."""
    results = []
    for gid, data in active_goals.items():
        results.append({
            "id": gid,
            "topic": data.get("topic"),
            "status": data.get("status")
        })
    return {"goals": results}


@router.get("/goals/{goal_id}/recommendations")
async def get_goal_recommendations(
    goal_id: str,
    logger: logging.Logger = Depends(get_logger)
):
    """Get the search/source recommendations for a specific sub-topic."""
    if goal_id not in active_goals:
        raise HTTPException(status_code=404, detail="Goal not found")
        
    state_snapshot = active_goals[goal_id].get("state", {})
    sub_topics = state_snapshot.get("sub_topics", [])
    
    if not sub_topics:
        logger.warning(f"No recommendations available for {goal_id} yet.")
        return {"recommendations": []}
        
    # Re-instantiate decomposer just for recommendation logic (Graph already did this)
    # Ideally LangGraph state holds this natively
    recs = state_snapshot.get("recommendations", [])
    
    return {
        "goal_id": goal_id,
        "sub_topics": sub_topics,
        "recommendations": recs
    }


@router.post("/goals/{goal_id}/process")
async def process_learning_sources(
    goal_id: str,
    req: ProcessRequest,
    config: Dict[str, Any] = Depends(get_config),
    logger: logging.Logger = Depends(get_logger)
):
    """
    Provide sources for a paused learning graph to resume ingestion,
    extract facts, build vectors, and assess readiness.
    """
    if goal_id not in active_goals:
        raise HTTPException(status_code=404, detail="Goal not found")
        
    if not req.sources:
        raise HTTPException(status_code=400, detail="No sources provided")
        
    logger.info(f"Processing {len(req.sources)} sources for goal {goal_id}")
    
    agent = get_agent(goal_id, config, logger)
    
    try:
        # Convert Pydantic to generic dict
        sources_list = [s.dict() for s in req.sources]
        
        # Resume LangGraph logic from await_sources -> process_sources
        result = agent.provide_sources(goal_id, sources_list)
        
        new_status = result.get("status", "unknown")
        active_goals[goal_id]["status"] = new_status
        active_goals[goal_id]["state"] = result
        
        return {
            "goal_id": goal_id,
            "status": new_status,
            "readiness_score": result.get("readiness_score", 0.0),
            "feedback": result.get("feedback", "")
        }
    except Exception as e:
        logger.error(f"Failed to process sources for goal: {e}")
        raise HTTPException(status_code=500, detail="Error resuming learning graph.")
