"""
General API Router
Root and health endpoints.
"""

from typing import Any, Dict

from fastapi import APIRouter

router = APIRouter(tags=["General"])


@router.get(
    "/",
    response_model=Dict[str, Any],
    summary="API Root",
    description="Returns basic API information and available endpoints. No authentication required.",
    responses={
        200: {
            "description": "Successful response with API information",
            "content": {
                "application/json": {
                    "example": {
                        "message": "ALP Web API",
                        "version": "4.0.0",
                        "endpoints": {
                            "status": "/status",
                            "chat": "/chat",
                            "health": "/health",
                            "docs": "/docs",
                            "ingest": "/ingest",
                            "metrics": "/metrics",
                        },
                        "authentication": "All endpoints except /health and /docs require API key via X-API-Key header",
                    }
                }
            },
        }
    },
)
async def root() -> Dict[str, Any]:
    """Root endpoint - API discovery and basic information."""
    return {
        "message": "ALP Web API",
        "version": "4.0.0",
        "endpoints": {
            "status": "/status",
            "chat": "/chat",
            "health": "/health",
            "docs": "/docs",
            "ingest": "/ingest",
            "metrics": "/metrics",
        },
        "authentication": "All endpoints except /health and /docs require API key via X-API-Key header",
    }


@router.get(
    "/health",
    summary="Health Check",
    description="Simple health check endpoint for monitoring and load balancers. No authentication required.",
    tags=["Health"],
    responses={
        200: {
            "description": "Service is healthy",
            "content": {"application/json": {"example": {"status": "healthy"}}},
        }
    },
)
async def health_check():
    """Health check endpoint - returns service health status."""
    return {"status": "healthy"}
