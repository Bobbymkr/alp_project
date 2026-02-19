"""
Advisory Router API Endpoints.

Provides REST endpoints for the Advisory Engine: evaluating decisions,
generating insights, and exporting domain knowledge reports.

Author: Jordan (Product Engineer)
Phase: 6 — Advisory Mode
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from src.advisor import Advisor
from src.learning.knowledge_exporter import KnowledgeExporter
from src.retriever.graph_retriever import GraphRetriever
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.domain_readiness import DomainReadiness
from src.learning.perspective_balancer import PerspectiveBalancer
from src.learning.knowledge_graph import KnowledgeGraphProvider
try:
    from src.learning.graph_neo4j import GraphNeo4j
    from src.learning.graph_networkx import GraphNetworkX
except ImportError:
    pass


# Instantiate router
router = APIRouter(prefix="/api/advisory", tags=["Advisory"])


# ──────────────────────────────────────────────
# Pydantic Models for Validation
# ──────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    claim: str
    domain: Optional[str] = None


class AnalyzeResponse(BaseModel):
    claim: str
    evaluation_tier: str
    conclusion: str
    evidence: List[str]


class InsightResponse(BaseModel):
    domain: str
    insights: List[Dict[str, Any]]


class ExportResponse(BaseModel):
    domain: str
    report: str


# ──────────────────────────────────────────────
# Dependencies
# ──────────────────────────────────────────────

def get_config(request: Request) -> Dict[str, Any]:
    """Extract configuration state from the app context."""
    return request.app.state.config


def get_logger() -> logging.Logger:
    return logging.getLogger("advisory_router")


def get_kg_provider(config: Dict[str, Any], logger: logging.Logger) -> KnowledgeGraphProvider:
    """Initialize Knowledge Graph depending on configuration."""
    kg_config = config.get("knowledge_graph", {})
    provider_type = kg_config.get("provider", "networkx")
    
    try:
        if provider_type == "neo4j":
            return GraphNeo4j(config, logger)
        return GraphNetworkX(config, logger)
    except Exception as e:
        logger.error(f"Failed to initialize KG provider: {e}")
        return GraphNetworkX(config, logger)


def get_advisor_services(
    config: Dict[str, Any] = Depends(get_config),
    logger: logging.Logger = Depends(get_logger)
) -> Dict[str, Any]:
    """Dependency injection wrapper returning necessary services."""
    kg = get_kg_provider(config, logger)
    
    # We pass a simple mock VectorStore here for MVP endpoints unless 
    # we have app state chroma client initialized in main.py
    class MockVectorStore:
        def similarity_search(self, q, k=4): return []
        
    retriever = GraphRetriever(config, kg, MockVectorStore(), logger)
    synthesis = SynthesisEngine(kg, logger)
    readiness = DomainReadiness(kg, logger)
    balancer = PerspectiveBalancer(kg, logger)
    
    advisor = Advisor(config, retriever, synthesis, balancer, logger)
    exporter = KnowledgeExporter(kg, synthesis, readiness, balancer, logger)
    
    return {
        "advisor": advisor,
        "exporter": exporter
    }


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_decision(
    req: AnalyzeRequest,
    services: Dict[str, Any] = Depends(get_advisor_services)
):
    """
    Evaluate a claim or proposed decision against the Knowledge Graph.
    Returns Evidence Based, Inferred, or Unknown evaluation.
    """
    advisor: Advisor = services["advisor"]
    
    try:
        result = advisor.analyze_decision(req.claim, req.domain or "")
        return AnalyzeResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/insights/{domain}", response_model=InsightResponse)
async def get_insights(
    domain: str,
    services: Dict[str, Any] = Depends(get_advisor_services)
):
    """
    Proactively generate insights by combining patterns and inference chains
    for a given domain. Use 'global' for all data.
    """
    advisor: Advisor = services["advisor"]
    domain_filter = None if domain.lower() == "global" else domain
    
    try:
        insights = advisor.generate_insights(domain_filter)
        return InsightResponse(domain=domain, insights=insights)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insight generation failed: {str(e)}")


@router.get("/export/{domain}", response_model=ExportResponse)
async def export_knowledge(
    domain: str,
    format: str = "markdown",
    services: Dict[str, Any] = Depends(get_advisor_services)
):
    """
    Generate a comprehensive markdown report assessing domain readiness,
    gaps, insights, and evidence balance. Use 'global' for all data.
    """
    exporter: KnowledgeExporter = services["exporter"]
    domain_filter = None if domain.lower() == "global" else domain
    
    try:
        report = exporter.export(domain_filter, format)
        return ExportResponse(domain=domain, report=report)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")
