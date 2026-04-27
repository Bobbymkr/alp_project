"""
Domain Readiness Assessment Module.

Scores the depth of understanding the system holds over a given domain
by analyzing Knowledge Graph density, diversity, and inferential length.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 5 — Evaluation
"""

import logging
from typing import Any, Dict, List, Optional

from src.interfaces.factories import ensure_knowledge_graph_provider
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider, KnowledgeGraphStats


class DomainReadiness:
    """Evaluates how thoroughly the system understands a topic domain."""

    def __init__(self, kg_provider: Any, logger: logging.Logger):
        self.kg: ABCKnowledgeGraphProvider = ensure_knowledge_graph_provider(
            kg_provider
        )
        self.logger = logger

    def assess(self, domain_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Produce a ReadinessReport evaluating structural understanding.
        """
        self.logger.info(f"Assessing domain readiness for: {domain_filter or 'global'}")
        
        if not self.kg.is_connected():
            return self._empty_report()
            
        # Get raw stats from knowledge graph
        stats = self.kg.get_stats()
        node_count = stats.node_count
        edge_count = stats.edge_count
        density = self._calculate_density(stats)
        
        if node_count == 0:
            return self._empty_report()
            
        # 1. Concept Coverage (Heuristic: >20 nodes = mature)
        coverage_score = min(1.0, node_count / 20.0)
        
        # 2. Graph Connectivity (Heuristic: Need at least 1.5 edges per node on average for good linkage)
        avg_degree = (edge_count * 2) / node_count if node_count > 0 else 0
        connectivity_score = min(1.0, avg_degree / 3.0) 
        
        # 3. Blended Readiness
        readiness_score = (coverage_score * 0.4) + (connectivity_score * 0.6)
        
        # 4. Generate Gaps / Recommendations
        gaps = self._identify_structural_gaps(stats)
        
        report = {
            "domain": domain_filter or "global",
            "scores": {
                "overall_readiness": round(readiness_score, 3),
                "concept_coverage": round(coverage_score, 3),
                "connectivity": round(connectivity_score, 3)
            },
            "metrics": {
                "node_count": node_count,
                "edge_count": edge_count,
                "density": round(density, 4)
            },
            "gaps": gaps,
            "status": self._determine_status(readiness_score)
        }
        
        return report

    def _identify_structural_gaps(
        self, stats: KnowledgeGraphStats
    ) -> List[Dict[str, Any]]:
        """Identify what the graph needs to reach 'mature' understanding."""
        gaps = []
        nodes = stats.node_count
        edges = stats.edge_count
        
        if nodes < 10:
            gaps.append({
                "type": "Low Coverage",
                "recommendation": "Ingest more foundational documents to expand entity definitions."
            })
            
        if nodes > 5 and edges < nodes:
            gaps.append({
                "type": "Low Connectivity",
                "recommendation": "Many isolated nodes. Search for documents explaining relationships between existing concepts."
            })
            
        # Typically we'd also flag contradiction pockets here
        return gaps

    def _determine_status(self, score: float) -> str:
        """Map score to human readable string."""
        if score >= 0.8:
            return "MATURE"
        elif score >= 0.5:
            return "DEVELOPING"
        else:
            return "SPARSE"

    def _empty_report(self) -> Dict[str, Any]:
        """Fallback for disconnected graphs."""
        return {
            "domain": "unknown",
            "scores": {
                "overall_readiness": 0.0,
                "concept_coverage": 0.0,
                "connectivity": 0.0
            },
            "metrics": {
                "node_count": 0,
                "edge_count": 0,
                "density": 0.0
            },
            "gaps": [{"type": "Disconnected", "recommendation": "Connect to Graph Database"}],
            "status": "SPARSE"
        }

    def _calculate_density(self, stats: KnowledgeGraphStats) -> float:
        """Estimate directed density from interface stats."""
        if stats.node_count <= 1:
            return 0.0
        return stats.edge_count / (stats.node_count * (stats.node_count - 1))
