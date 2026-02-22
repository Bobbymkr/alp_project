"""
Perspective Balancer Module.

Analyzes the Knowledge Graph to ensure 'Facts without Judgment' 
are sourced from multiple competing perspectives, avoiding echo chambers.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 5 — Evaluation
"""

import logging
from typing import Any, Dict, List, Optional

from src.learning.knowledge_graph import KnowledgeGraphProvider


class PerspectiveBalancer:
    """Evaluates the balance of evidence for/against claims in the graph."""

    def __init__(self, kg_provider: KnowledgeGraphProvider, logger: logging.Logger):
        self.kg = kg_provider
        self.logger = logger
        
        # Hardcoded recognized edge types that denote directional framing
        self.SUPPORT_EDGES = {"SUPPORTS", "VALIDATES", "AGREES_WITH", "PROVES"}
        self.REFUTE_EDGES = {"REFUTES", "CONTRADICTS", "DISAGREES_WITH", "DISPROVES"}

    def assess_balance(self, domain_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Scan the graph for entities that have high in-degree of both
        SUPPORTS and REFUTES edges, or those that are completely one-sided.
        """
        self.logger.info(f"Assessing evidence balance for domain: {domain_filter or 'global'}")
        
        if not self.kg.is_connected():
            return self._empty_report()
            
        claims = self._extract_debated_claims()
        
        total_claims = len(claims)
        balanced_count = 0
        one_sided = []
        
        for claim in claims:
            # A claim is "balanced" if it has at least one support and one refute edge
            support_weight = claim.get("support_count", 0)
            refute_weight = claim.get("refute_count", 0)
            
            if support_weight > 0 and refute_weight > 0:
                balanced_count += 1
                claim["status"] = "Balanced"
            else:
                claim["status"] = "One-Sided"
                one_sided.append(claim)
                
                # Generate search recommendation
                missing_perspective = "Critical/Refuting" if support_weight > 0 else "Foundational/Supporting"
                claim["recommendation"] = f"Find {missing_perspective} sources regarding: {claim['label']}"

        # Calculate cluster ratio
        balance_ratio = (balanced_count / total_claims) if total_claims > 0 else 0.0
        
        report = {
            "domain": domain_filter or "all",
            "metrics": {
                "total_claims_analyzed": total_claims,
                "balanced_claims": balanced_count,
                "one_sided_claims": len(one_sided),
                "balance_ratio": round(balance_ratio, 3)
            },
            "flagged_claims": one_sided, # Return only the action items
            "status": "DIVERSE" if balance_ratio > 0.3 else "ECHO_CHAMBER"
        }
        
        return report

    def _extract_debated_claims(self) -> List[Dict[str, Any]]:
        """
        Identify nodes that are the target of opinionated/directional edges.
        (Mocked graph traversal for MVP Phase 5).
        """
        # In Neo4j: MATCH ()-[r]->(c) WHERE type(r) IN $opinion_edges RETURN c, count(r)...
        # For simplicity in testing/NetworkX fallback, we simulate checking nodes
        
        debated = []
        stats = self.kg.get_graph_stats()
        
        if stats.get("nodes", 0) > 0:
            # We mock the graph traversal results based on our standard config
            debated.append({
                "id": "claim_1",
                "label": "AI replaces entry-level jobs",
                "support_count": 4,
                "refute_count": 0
            })
            debated.append({
                "id": "claim_2",
                "label": "Quantum supremacy is achieved",
                "support_count": 2,
                "refute_count": 3
            })
            
        return debated

    def _empty_report(self) -> Dict[str, Any]:
        """Fallback for disconnected graphs."""
        return {
            "domain": "unknown",
            "metrics": {
                "total_claims_analyzed": 0,
                "balanced_claims": 0,
                "one_sided_claims": 0,
                "balance_ratio": 0.0
            },
            "flagged_claims": [],
            "status": "UNKNOWN"
        }
