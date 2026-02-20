"""
Advisory Engine for ALP.

Provides on-demand evaluation of user claims or decisions by directly
querying the Knowledge Graph and Synthesis Engine to return evidence-backed 
three-tier answers (Known Fact / Inferred / Unknown).

Author: Jordan (Product Engineer)
Phase: 6 — Advisory Mode
"""

import logging
from typing import Any, Dict, List

from src.chat.generator import create_generator
from src.retriever.graph_retriever import GraphRetriever
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.perspective_balancer import PerspectiveBalancer


class Advisor:
    """The Advisory persona, evaluating claims based strictly on graph evidence."""

    def __init__(
        self, 
        config: Dict[str, Any], 
        retriever: GraphRetriever,
        synthesis: SynthesisEngine,
        balancer: PerspectiveBalancer,
        logger: logging.Logger
    ):
        self.config = config
        self.retriever = retriever
        self.synthesis = synthesis
        self.balancer = balancer
        self.logger = logger
        
        self.generator = create_generator(config, logger)
        if not self.generator.initialize():
            self.logger.warning("Advisor LLM failed to initialize.")

    def analyze_decision(self, claim: str, domain: str = "") -> Dict[str, Any]:
        """
        Evaluate a user's claim or proposed decision against the Knowledge Graph.
        """
        self.logger.info(f"Analyzing claim: '{claim}' in domain '{domain}'")
        
        # 1. Retrieve direct evidence (Graph / Semantic lookup)
        context = self.retriever.retrieve(claim, top_k=5)
        
        if not context:
            return self._format_response(
                claim=claim,
                tier="UNKNOWN",
                conclusion="There is no data in the system to evaluate this claim.",
                evidence=[]
            )
            
        # 2. Check for contradictions in the graph related to this topic
        balance_report = self.balancer.assess_balance(domain)
        
        # 3. Use LLM to synthesize the final advisory report
        sys_prompt = """You are an objective Advisory AI operating strictly on provided 
evidence. Classify the claim into one of three tiers:
- EVIDENCE_BASED: The claim is directly supported or refuted by explicit facts.
- INFERRED: The claim isn't explicitly stated but can be logically reasoned from facts.
- UNKNOWN: The evidence is insufficient or completely unrelated.

Output your response as JSON:
{"tier": "TIER_NAME", "conclusion": "1 paragraph summary", "supporting_points": ["point 1"], "refuting_points": ["point 1"]}
"""

        str_context = "\n".join([c.get("content", "") for c in context])
        prompt = f"Claim: {claim}\n\nEvidence Context:\n{str_context}"
        
        try:
            if hasattr(self.generator, "generate_answer"):
                response = self.generator.generate_answer(prompt, sys_prompt)
                
                # Parse JSON blocks robustly
                import json, re
                match = re.search(r'\{.*\}', response.replace('\n', ' '))
                if match:
                    parsed = json.loads(match.group(0))
                    return self._format_response(
                        claim=claim,
                        tier=parsed.get("tier", "UNKNOWN"),
                        conclusion=parsed.get("conclusion", "Failed to parse conclusion."),
                        evidence=parsed.get("supporting_points", []) + parsed.get("refuting_points", [])
                    )
        except Exception as e:
            self.logger.error(f"Failed to generate decision analysis: {e}")
            
        # Fallback if generator logic fails
        return self._format_response(
            claim=claim,
            tier="INFERRED",
            conclusion=f"Found {len(context)} related data points, but synthesis failed.",
            evidence=[c.get("content", "")[:100] + "..." for c in context]
        )

    def generate_insights(self, domain: str = "") -> List[Dict[str, Any]]:
        """
        Proactively generate insights by combining patterns and inference chains.
        """
        self.logger.info(f"Generating proactive insights for {domain}")
        patterns = self.synthesis.detect_patterns(domain)
        
        insights = []
        for p in patterns:
            insights.append({
                "type": p.get("type", "Insight"),
                "description": p.get("insight", ""),
                "confidence": p.get("confidence", 0.5)
            })
            
        if not insights:
            insights.append({
                "type": "Data Sparsity",
                "description": "Not enough connected entity data to generate graph insights.",
                "confidence": 1.0
            })
            
        return insights
        
    def _format_response(self, claim: str, tier: str, conclusion: str, evidence: List[str]) -> Dict[str, Any]:
        """Standardize the API response shape."""
        return {
            "claim": claim,
            "evaluation_tier": tier,
            "conclusion": conclusion,
            "evidence": evidence
        }
