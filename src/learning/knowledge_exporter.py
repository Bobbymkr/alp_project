"""
Knowledge Exporter for ALP.

Generates standalone Markdown reports synthesizing the current
understanding of a domain based on Graph Connectivity, Insights, 
and Gap Analysis.

Author: Jordan (Product Engineer)
Phase: 6 — Advisory Mode
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

from src.interfaces.factories import ensure_knowledge_graph_provider
from src.interfaces.knowledge_graph import ABCKnowledgeGraphProvider
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.domain_readiness import DomainReadiness
from src.learning.perspective_balancer import PerspectiveBalancer


class KnowledgeExporter:
    """Consolidates graph knowledge into exported documents."""

    def __init__(
        self,
        kg_provider: Any,
        synthesis: SynthesisEngine,
        readiness: DomainReadiness,
        balancer: PerspectiveBalancer,
        logger: logging.Logger
    ):
        self.kg: ABCKnowledgeGraphProvider = ensure_knowledge_graph_provider(
            kg_provider
        )
        self.synthesis = synthesis
        self.readiness = readiness
        self.balancer = balancer
        self.logger = logger

    def export(self, domain_filter: Optional[str] = None, format: str = "markdown") -> str:
        """
        Generate a comprehensive domain report in memory as a string.
        """
        self.logger.info(f"Generating knowledge export for {domain_filter or 'Global'}")
        
        domain_name = domain_filter or "Global Knowledge Base"
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Collect Data
        readiness = self.readiness.assess(domain_filter)
        insights = self.synthesis.detect_patterns(domain_filter)
        balance = self.balancer.assess_balance(domain_filter)
        gaps = self.synthesis.find_knowledge_gaps()
        
        # Assemble Markdown Document
        doc = []
        doc.append(f"# Sub-Agent Domain Report: {domain_name}")
        doc.append(f"**Generated:** {date_str}")
        doc.append("---")
        
        # 1. Executive Overview / Status
        doc.append("## 1. Domain Readiness & Architecture 🧠")
        doc.append(f"- **Status**: `{readiness.get('status', 'Unknown')}`")
        doc.append(f"- **Overall Readiness Score**: {readiness.get('scores', {}).get('overall_readiness', 0.0) * 100:.1f}%")
        doc.append(f"- **Concept Nodes**: {readiness.get('metrics', {}).get('node_count', 0)}")
        doc.append(f"- **Explicit Connections**: {readiness.get('metrics', {}).get('edge_count', 0)}")
        doc.append(f"- **Graph Density**: {readiness.get('metrics', {}).get('density', 0.0):.4f}")
        doc.append("")
        
        # 2. Key Synthesis & Insights
        doc.append("## 2. Key Insights & Synthesis 📊")
        if not insights:
            doc.append("*No complex structural insights discovered yet.*")
        else:
            for i, p in enumerate(insights, 1):
                doc.append(f"### 2.{i} {p.get('type')}")
                doc.append(f"> {p.get('insight') or p.get('description', '')}")
                doc.append(f"*(Confidence: {p.get('confidence', 0.0) * 100:.0f}%)*")
        doc.append("")
        
        # 3. Evidence Balance & Contradictions
        doc.append("## 3. Evidence Balance & Contradictions ⚖️")
        doc.append(f"- **Perspective Status**: `{balance.get('status', 'Unknown')}`")
        doc.append(f"- **Total Debated Claims**: {balance.get('metrics', {}).get('total_claims_analyzed', 0)}")
        doc.append(f"- **Balanced Ratio**: {balance.get('metrics', {}).get('balance_ratio', 0.0) * 100:.1f}%")
        doc.append("")
        
        flagged = balance.get("flagged_claims", [])
        if flagged:
            doc.append("### Flagged One-Sided Claims (Echo Chamber Risk)")
            for claim in flagged:
                doc.append(f"- **{claim.get('label', '')}**\n  - *Risk*: {claim.get('status', '')} (Supported: {claim.get('support_count', 0)} | Refuted: {claim.get('refute_count', 0)})\n  - *Action*: {claim.get('recommendation', '')}")
        else:
            doc.append("*No significant one-sided echo chambers detected.*")
        doc.append("")
        
        # 4. Gaps and Recommended Reading
        doc.append("## 4. Knowledge Gaps & Next Steps 🎯")
        gaps.extend(readiness.get("gaps", []))
        
        if not gaps:
            doc.append("*Domain heavily mapped. No immediate critical gaps.*")
        else:
            seen_recs = set() # Deduplicate simple gaps
            for gap in gaps:
                rec = gap.get("recommendation", "")
                if rec and rec not in seen_recs:
                    seen_recs.add(rec)
                    doc.append(f"- [ ] **{gap.get('type', 'Structural Gap')}**: {rec}")
                    
        return "\n".join(doc)

    def export_to_file(self, output_dir: str, domain_filter: Optional[str] = None, format: str = "markdown") -> str:
        """
        Write the consolidated report to a tangible file.
        Returns the absolute filepath.
        """
        report_data = self.export(domain_filter, format)
        
        os.makedirs(output_dir, exist_ok=True)
        
        safe_domain = (domain_filter or "global").replace(" ", "_").lower()
        date_str = datetime.now().strftime("%Y%m%d")
        filename = f"knowledge_report_{safe_domain}_{date_str}.md"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report_data)
            
        self.logger.info(f"Knowledge Export complete: {filepath}")
        return filepath
