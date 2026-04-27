"""
Perspective Balancer Module.

Analyzes the Knowledge Graph to ensure 'Facts without Judgment' 
are sourced from multiple competing perspectives, avoiding echo chambers.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 5 — Evaluation
"""

import logging
from typing import Any, Dict, List, Optional

from src.interfaces.factories import ensure_knowledge_graph_provider
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider
from src.perspective.models import ConflictCluster


class PerspectiveBalancer:
    """Evaluates the balance of evidence for/against claims in the graph."""

    def __init__(self, kg_provider: Any, logger: logging.Logger):
        self.kg: ABCKnowledgeGraphProvider = ensure_knowledge_graph_provider(
            kg_provider
        )
        self.logger = logger

        # Recognized edge types that denote directional framing.
        self.SUPPORT_EDGES = {"SUPPORTS", "VALIDATES", "AGREES_WITH", "PROVES"}
        self.REFUTE_EDGES = {"REFUTES", "CONTRADICTS", "DISAGREES_WITH", "DISPROVES"}

    def assess_balance(self, domain_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Scan the graph for entities that have high in-degree of both
        SUPPORTS and REFUTES edges, or those that are completely one-sided.
        """
        self.logger.info(
            f"Assessing evidence balance for domain: {domain_filter or 'global'}"
        )

        if not self.kg.is_connected():
            return self._empty_report()

        claims = self._extract_debated_claims(domain_filter=domain_filter)
        conflict_clusters = self.identify_conflict_clusters(domain_filter=domain_filter)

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
                missing_perspective = (
                    "Critical/Refuting"
                    if support_weight > 0
                    else "Foundational/Supporting"
                )
                claim["recommendation"] = f"Find {missing_perspective} sources regarding: {claim['label']}"

        # Calculate cluster ratio
        balance_ratio = (balanced_count / total_claims) if total_claims > 0 else 0.0

        report = {
            "domain": domain_filter or "all",
            "metrics": {
                "total_claims_analyzed": total_claims,
                "balanced_claims": balanced_count,
                "one_sided_claims": len(one_sided),
                "balance_ratio": round(balance_ratio, 3),
            },
            "flagged_claims": one_sided,
            "conflict_clusters": [cluster.to_dict() for cluster in conflict_clusters],
            "status": "DIVERSE" if balance_ratio > 0.3 else "ECHO_CHAMBER",
        }

        return report

    def identify_conflict_clusters(
        self,
        domain_filter: Optional[str] = None,
    ) -> List[ConflictCluster]:
        """Build graph-backed conflict clusters from directional evidence edges."""
        clusters: List[ConflictCluster] = []
        for claim in self._extract_debated_claims(domain_filter=domain_filter):
            if claim["support_count"] == 0 or claim["refute_count"] == 0:
                continue
            clusters.append(
                ConflictCluster(
                    cluster_id=f"conflict:{claim['id']}",
                    topic=claim["label"],
                    domain=domain_filter or str(claim.get("domain", "general")),
                    pro_chunks=claim.get("supporting_nodes", []),
                    con_chunks=claim.get("refuting_nodes", []),
                    neutral_chunks=[],
                    pro_strength=float(
                        claim.get("support_weight", claim.get("support_count", 0))
                    ),
                    con_strength=float(
                        claim.get("refute_weight", claim.get("refute_count", 0))
                    ),
                )
            )
        return clusters

    def _extract_debated_claims(
        self,
        domain_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Identify nodes that are the target of opinionated/directional edges.
        """
        debated: dict[str, Dict[str, Any]] = {}

        for source_id, _source_node in self.kg.iter_nodes():
            for target_id, edge in self.kg.get_neighbors(source_id):
                relation = edge.relation.upper()
                if relation not in self.SUPPORT_EDGES and relation not in self.REFUTE_EDGES:
                    continue

                target_node = self.kg.get_node(target_id)
                if target_node is None:
                    continue

                if not self._is_debatable_node(target_node):
                    continue

                if domain_filter and not self._matches_domain_filter(target_node, domain_filter):
                    continue

                claim = debated.setdefault(
                    target_id,
                    {
                        "id": target_id,
                        "label": target_node.label,
                        "node_type": target_node.node_type,
                        "domain": self._extract_domain(target_node),
                        "support_count": 0,
                        "refute_count": 0,
                        "support_weight": 0.0,
                        "refute_weight": 0.0,
                        "supporting_nodes": [],
                        "refuting_nodes": [],
                    },
                )

                edge_weight = float(edge.weight or edge.confidence or 1.0)
                if relation in self.SUPPORT_EDGES:
                    claim["support_count"] += 1
                    claim["support_weight"] += edge_weight
                    claim["supporting_nodes"].append(source_id)
                else:
                    claim["refute_count"] += 1
                    claim["refute_weight"] += edge_weight
                    claim["refuting_nodes"].append(source_id)

        return sorted(
            debated.values(),
            key=lambda claim: (
                -min(claim["support_count"], claim["refute_count"]),
                -(claim["support_count"] + claim["refute_count"]),
                claim["label"],
            ),
        )

    def _empty_report(self) -> Dict[str, Any]:
        """Fallback for disconnected graphs."""
        return {
            "domain": "unknown",
            "metrics": {
                "total_claims_analyzed": 0,
                "balanced_claims": 0,
                "one_sided_claims": 0,
                "balance_ratio": 0.0,
            },
            "flagged_claims": [],
            "conflict_clusters": [],
            "status": "UNKNOWN",
        }

    @staticmethod
    def _extract_domain(node: Any) -> str:
        metadata = node.metadata or {}
        return str(
            metadata.get("domain")
            or metadata.get("domain_tag")
            or metadata.get("topic")
            or "general"
        )

    def _matches_domain_filter(self, node: Any, domain_filter: str) -> bool:
        metadata = node.metadata or {}
        if not metadata:
            return False
        normalized_filter = domain_filter.lower()
        values = [
            str(metadata.get("domain", "")),
            str(metadata.get("domain_tag", "")),
            str(metadata.get("topic", "")),
            str(node.label),
        ]
        return any(normalized_filter in value.lower() for value in values if value)

    @staticmethod
    def _is_debatable_node(node: Any) -> bool:
        node_type = str(getattr(node, "node_type", "") or "").lower()
        if node_type in {"claim", "assertion", "hypothesis", "decision", "question"}:
            return True

        metadata = getattr(node, "metadata", {}) or {}
        explicit_markers = [
            str(metadata.get("claim_type", "")),
            str(metadata.get("debate_target", "")),
            str(metadata.get("is_claim", "")),
        ]
        return any(marker.lower() in {"true", "claim", "assertion"} for marker in explicit_markers if marker)
