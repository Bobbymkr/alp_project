"""
Perspectives API Router
Multi-perspective analysis and domain management endpoints.
"""

import json
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from api.models.perspectives import (
    ConflictDetailResponse,
    ConflictListResponse,
    DomainListResponse,
    DomainRequest,
    DomainSourceRequest,
    DomainStatusResponse,
    PerspectiveChatRequest,
    PerspectiveChatResponse,
    PerspectiveSource,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_chat_engine, get_config, get_logger
from api.core.state import app_state

router = APIRouter(tags=["Multi-Perspective"])

chat_available = True


@router.post(
    "/chat/perspectives",
    response_model=PerspectiveChatResponse,
    summary="Multi-Perspective Chat",
    description="Ask a question with multi-perspective analysis. Returns synthesis, "
    "grouped perspectives (pro/con/neutral), detected conflicts, and confidence scores.",
    responses={
        200: {"description": "Multi-perspective analysis completed"},
        401: {"description": "Invalid or missing API key"},
        503: {"description": "Perspective module not available"},
        500: {"description": "Processing error"},
    },
    dependencies=[Depends(get_api_key)],
)
async def perspective_chat_endpoint(
    request: PerspectiveChatRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """
    Process query with multi-perspective analysis.

    Features:
    - Retrieves chunks grouped by perspective (pro/con/neutral)
    - Detects conflicts between opposing viewpoints
    - Calculates confidence scores per perspective
    - Generates balanced synthesis answer
    """
    logger = get_logger()

    if not chat_available:
        raise HTTPException(status_code=503, detail="Chat module not available")

    try:
        engine = get_chat_engine()

        if not hasattr(engine, "ask_question_with_perspectives"):
            raise HTTPException(
                status_code=503,
                detail="Multi-perspective feature not available. Enable in config.",
            )

        if logger:
            logger.info(f"Perspective chat query: {request.query[:50]}...")

        result = engine.ask_question_with_perspectives(
            question=request.query, domain=request.domain
        )

        sources = [
            PerspectiveSource(
                file=s.get("file", "Unknown"),
                page=s.get("page", "Unknown"),
                similarity=s.get("similarity", 0.0),
                perspective=s.get("perspective", "unclassified"),
            )
            for s in result.get("sources", [])
        ]

        return PerspectiveChatResponse(
            question=result.get("question", request.query),
            synthesis=result.get("synthesis", ""),
            perspectives=result.get("perspectives", {}),
            conflicts=result.get("conflicts", []),
            confidences=result.get("confidences", {}),
            sources=sources,
            has_conflicts=result.get("has_conflicts", False),
            dominant_perspective=result.get("dominant_perspective", "neutral"),
            metadata=result.get("metadata", {}),
        )

    except HTTPException:
        raise
    except Exception as e:
        if logger:
            logger.error(f"Perspective chat error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Perspective analysis failed: {str(e)}"
        ) from e


@router.get(
    "/domains",
    response_model=DomainListResponse,
    summary="List Domains",
    description="List all configured knowledge domains with their status and statistics.",
    responses={
        200: {"description": "Domain list retrieved"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_domains_endpoint(api_key: APIKeyModel = Depends(get_api_key)):
    """List all knowledge domains."""
    config = get_config()
    logger = get_logger()

    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(config, logger)
        domains = registry.list_domains()

        domain_list = [
            {
                "domain_id": d.domain_id,
                "name": d.name,
                "status": d.status,
                "total_chunks": d.total_chunks,
                "sources_count": len(d.sources),
                "conflict_clusters": d.conflict_clusters,
                "created_at": d.created_at,
            }
            for d in domains
        ]

        return DomainListResponse(domains=domain_list, total_count=len(domain_list))

    except ImportError:
        return DomainListResponse(domains=[], total_count=0)
    except Exception as e:
        if logger:
            logger.error(f"Error listing domains: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to list domains: {str(e)}"
        ) from e


@router.post(
    "/domains/request",
    response_model=DomainStatusResponse,
    summary="Request Domain Learning",
    description="Request a new domain to be learned. Sources must be approved before ingestion.",
    responses={
        200: {"description": "Domain request created"},
        400: {"description": "Domain already exists"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def request_domain_endpoint(
    request: DomainRequest, api_key: APIKeyModel = Depends(get_api_key)
):
    """Request a new knowledge domain."""
    config = get_config()
    logger = get_logger()

    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(config, logger)

        existing = registry.get_domain(request.domain_id)
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Domain '{request.domain_id}' already exists",
            )

        domain = registry.create_domain(
            domain_id=request.domain_id,
            name=request.name,
            description=request.description or "",
        )

        return DomainStatusResponse(
            domain_id=domain.domain_id,
            name=domain.name,
            status=domain.status,
            total_chunks=domain.total_chunks,
            sources_count=len(domain.sources),
            perspectives_breakdown=domain.perspectives_count,
            conflict_clusters=domain.conflict_clusters,
            last_updated=domain.updated_at,
        )

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if logger:
            logger.error(f"Error creating domain: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to create domain: {str(e)}"
        ) from e


@router.get(
    "/domains/{domain_id}/status",
    response_model=DomainStatusResponse,
    summary="Get Domain Status",
    description="Get detailed status of a specific domain including sources and perspective breakdown.",
    responses={
        200: {"description": "Domain status retrieved"},
        404: {"description": "Domain not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_domain_status_endpoint(
    domain_id: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """Get status of a specific domain."""
    config = get_config()
    logger = get_logger()

    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(config, logger)
        domain = registry.get_domain(domain_id)

        if not domain:
            raise HTTPException(
                status_code=404, detail=f"Domain '{domain_id}' not found"
            )

        return DomainStatusResponse(
            domain_id=domain.domain_id,
            name=domain.name,
            status=domain.status,
            total_chunks=domain.total_chunks,
            sources_count=len(domain.sources),
            perspectives_breakdown=domain.perspectives_count,
            conflict_clusters=domain.conflict_clusters,
            last_updated=domain.updated_at,
        )

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if logger:
            logger.error(f"Error getting domain status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get domain status: {str(e)}"
        ) from e


@router.post(
    "/domains/{domain_id}/sources",
    summary="Add Source to Domain",
    description="Add a new source to a domain for approval before ingestion.",
    responses={
        200: {"description": "Source added pending approval"},
        404: {"description": "Domain not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def add_domain_source_endpoint(
    domain_id: str,
    request: DomainSourceRequest,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """Add a source to a domain."""
    config = get_config()
    logger = get_logger()

    try:
        from src.perspective import DomainRegistry, DomainSource

        registry = DomainRegistry(config, logger)
        domain = registry.get_domain(domain_id)

        if not domain:
            raise HTTPException(
                status_code=404, detail=f"Domain '{domain_id}' not found"
            )

        source = DomainSource(
            source_id=f"src_{len(domain.sources) + 1}",
            source_type=request.source_type,
            url_or_path=request.url_or_path,
            title=request.title,
            author_or_channel=request.author_or_channel or "Unknown",
        )

        registry.add_source(domain_id, source)

        return {
            "status": "success",
            "message": "Source added pending approval",
            "source_id": source.source_id,
            "domain_id": domain_id,
        }

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if logger:
            logger.error(f"Error adding source: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to add source: {str(e)}"
        ) from e


@router.post(
    "/domains/{domain_id}/approve/{source_id}",
    summary="Approve Domain Source",
    description="Approve a pending source for ingestion into the domain.",
    responses={
        200: {"description": "Source approved"},
        404: {"description": "Domain or source not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def approve_domain_source_endpoint(
    domain_id: str,
    source_id: str,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """Approve a source for ingestion."""
    config = get_config()
    logger = get_logger()

    try:
        from src.perspective import DomainRegistry

        registry = DomainRegistry(config, logger)

        approved = registry.approve_source(domain_id, source_id, "api_user")

        if not approved:
            raise HTTPException(
                status_code=404,
                detail=f"Source '{source_id}' not found in domain '{domain_id}'",
            )

        return {
            "status": "success",
            "message": f"Source '{source_id}' approved",
            "domain_id": domain_id,
            "source_id": source_id,
        }

    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=503, detail="Domain management not available")
    except Exception as e:
        if logger:
            logger.error(f"Error approving source: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to approve source: {str(e)}"
        ) from e


@router.get(
    "/conflicts",
    response_model=ConflictListResponse,
    summary="List Conflicts",
    description="List all detected conflict clusters (debates) across domains.",
    responses={
        200: {"description": "Conflict list retrieved"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_conflicts_endpoint(
    domain: Optional[str] = None,
    limit: int = 20,
    api_key: APIKeyModel = Depends(get_api_key),
):
    """List all detected conflict clusters."""
    config = get_config()
    logger = get_logger()
    conflicts = []

    try:
        if config:
            conflict_config = config.get("perspectives", {}).get(
                "conflict_detection", {}
            )
            cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")

            if os.path.exists(cache_dir):
                for filename in os.listdir(cache_dir)[:limit]:
                    if filename.endswith(".json"):
                        try:
                            with open(os.path.join(cache_dir, filename)) as f:
                                data = json.load(f)
                                if domain and data.get("domain") != domain:
                                    continue
                                conflicts.append(
                                    {
                                        "cluster_id": filename.replace(".json", ""),
                                        "topic": data.get("topic", "Unknown"),
                                        "domain": data.get("domain", "general"),
                                        "consensus_score": data.get(
                                            "consensus_score", 0.5
                                        ),
                                    }
                                )
                        except Exception:
                            continue

        return ConflictListResponse(
            conflicts=conflicts,
            total_count=len(conflicts),
        )

    except Exception as e:
        if logger:
            logger.error(f"Error listing conflicts: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to list conflicts: {str(e)}"
        ) from e


@router.get(
    "/conflicts/{conflict_id}",
    response_model=ConflictDetailResponse,
    summary="Get Conflict Details",
    description="Get detailed information about a specific conflict cluster.",
    responses={
        200: {"description": "Conflict details retrieved"},
        404: {"description": "Conflict not found"},
        401: {"description": "Invalid or missing API key"},
    },
    dependencies=[Depends(get_api_key)],
)
async def get_conflict_detail_endpoint(
    conflict_id: str, api_key: APIKeyModel = Depends(get_api_key)
):
    """Get details of a specific conflict."""
    config = get_config()
    logger = get_logger()

    try:
        if not config:
            raise HTTPException(status_code=500, detail="System not initialized")

        conflict_config = config.get("perspectives", {}).get("conflict_detection", {})
        cache_dir = conflict_config.get("cache_dir", "data/conflict_cache")
        conflict_file = os.path.join(cache_dir, f"{conflict_id}.json")

        if not os.path.exists(conflict_file):
            raise HTTPException(
                status_code=404, detail=f"Conflict '{conflict_id}' not found"
            )

        with open(conflict_file) as f:
            data = json.load(f)

        return ConflictDetailResponse(
            conflict_id=conflict_id,
            topic=data.get("topic", "Unknown"),
            domain=data.get("domain", "general"),
            pro_chunks=data.get("pro_chunks", []),
            con_chunks=data.get("con_chunks", []),
            pro_strength=data.get("pro_strength", 0.0),
            con_strength=data.get("con_strength", 0.0),
            consensus_score=data.get("consensus_score", 0.5),
            created_at=data.get("created_at", ""),
        )

    except HTTPException:
        raise
    except Exception as e:
        if logger:
            logger.error(f"Error getting conflict details: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get conflict details: {str(e)}"
        ) from e
