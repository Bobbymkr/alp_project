"""
Metrics API Router
Status and metrics endpoints.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from api.models.common import APIKeyModel, StatusResponse, MetricsResponse
from api.core.dependencies import get_api_key, get_config, get_logger

router = APIRouter(prefix="", tags=["System"])


@router.get(
    "/status",
    response_model=StatusResponse,
    summary="System Status",
    description="Returns comprehensive system status including model information, "
    "device configuration, and document count. Requires API key authentication.",
    responses={
        200: {
            "description": "System status retrieved successfully",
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
    """
    config = get_config()
    logger = get_logger()

    try:
        model_name = config.get("model", {}).get("llm_model_name", "Unknown")
        device = config.get("model", {}).get("embedding_device", "cpu")

        document_count = 0
        auto_pilot_enabled = True
        pilot_confidence = "Not Run Yet"
        pilot_last_run = "Never"
        pilot_score = "N/A"

        try:
            from src.analytics import AnalyticsEngine

            analytics = AnalyticsEngine("config.yaml", logger)
            health = analytics.get_system_health()
            document_count = health.get("document_count", 0)

            auto_pilot_enabled = health.get("auto_pilot_enabled", True)
            pilot_confidence = health.get("pilot_confidence", "Not Run Yet")
            pilot_last_run = health.get("pilot_last_run", "Never")
            pilot_score = health.get("pilot_score", "N/A")

        except Exception as e:
            if logger:
                logger.warning(f"Could not get analytics data: {e}")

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
        if logger:
            logger.error(f"Error getting status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error getting status: {str(e)}"
        ) from e


@router.get(
    "/config",
    summary="Get Configuration",
    description="Get current configuration (sanitized).",
    dependencies=[Depends(get_api_key)],
)
async def get_config_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """
    Get current configuration (sanitized).

    Excludes sensitive information like passwords and API keys.
    """
    config = get_config()

    safe_config = {
        "model": config.get("model", {}),
        "text_processing": config.get("text_processing", {}),
        "rag": config.get("rag", {}),
        "version": config.get("system", {}).get("version", "Unknown"),
    }

    return safe_config
