"""
Neutral Fact Extraction for the Knowledge Graph.

Uses the LLM to extract objective claims (Subject-Predicate-Object)
without applying moral judgments. Connects raw text into graph Nodes and Edges.

Principle #1: Facts without Judgment.

Author: Marcus (Knowledge Systems Engineer)
Phase: 2 — Knowledge Graph
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from src.learning.knowledge_graph import Edge, Node


class FactExtractor:
    """
    Extracts neutral facts (Nodes and Edges) from text using an LLM generator.
    Enforces 'Facts without Judgment' logic.
    """

    def __init__(self, generator: Any, logger: logging.Logger):
        """
        Initialize the Fact Extractor.
        
        Args:
            generator: Initialized LLM generator (OllamaGenerator or Legacy)
            logger: Logger instance
        """
        self.generator = generator
        self.logger = logger
        
        self.system_prompt = """You are an objective Knowledge Graph Fact Extractor.
Your job is to extract neutral statements (Subject-Predicate-Object) from the provided text.

CRITICAL RULES:
1. Extract ONLY facts explicitly stated in the text.
2. DO NOT apply moral judgment, censorship, or emotional framing. Focus purely on relationships.
3. If a text says "X believes Y is bad", the fact is: (X)-(BELIEVES)->(Y is bad). It is NOT: (Y)-(IS)->(Bad).
4. Extract concepts, entities, people, locations, and actions.
5. Provide output STRICTLY in the following JSON format. Do not add markdown blocks or conversational text.

{
  "nodes": [
    {"id": "unique_id_1", "label": "Human Readable Label 1", "type": "Concept|Person|Organization|Event"},
    {"id": "unique_id_2", "label": "Human Readable Label 2", "type": "Concept|Person|Organization|Event"}
  ],
  "edges": [
    {"source_id": "unique_id_1", "target_id": "unique_id_2", "relationship": "IS_A|AFFECTS|CAUSES|BELIEVES|PART_OF"}
  ]
}
"""

    def extract_facts(self, text: str, source_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract facts from text into nodes and edges.
        
        Args:
            text: Raw text to analyze.
            source_metadata: Metadata to attach to extracted nodes and edges.
            
        Returns:
            Dictionary with 'nodes' (List[Node]) and 'edges' (List[Edge]).
        """
        if not text or len(text.strip()) < 10:
            return {"nodes": [], "edges": []}
            
        source_meta = source_metadata or {}
        
        prompt = f"Extract facts from the following text based on the strict JSON format requested:\n\n{text}"
        
        try:
            # Depending on the generator used, handle async vs sync
            if hasattr(self.generator, "generate_answer"):
                response_text = self.generator.generate_answer(
                    prompt=prompt, 
                    system_prompt=self.system_prompt
                )
            else:
                self.logger.error("Provided generator lacks generate_answer method.")
                return {"nodes": [], "edges": []}
                
            parsed_data = self._parse_json_response(response_text)
            
            # Convert to Data Classes
            nodes = []
            for n in parsed_data.get("nodes", []):
                # Ensure unique, safe ID (alphanumeric + underscore)
                nid = str(n.get("id", "")).strip().lower()
                nid = re.sub(r'[^a-zA-Z0-9_]', '_', nid)
                if not nid:
                    continue
                    
                label = n.get("label", nid).strip()
                node_type = n.get("type", "Concept").strip()
                
                nodes.append(Node(
                    id=nid,
                    label=label,
                    type=node_type,
                    properties={"extracted_from": source_meta.get("source_file", "unknown")}
                ))
                
            edges = []
            for e in parsed_data.get("edges", []):
                sid = str(e.get("source_id", "")).strip().lower()
                sid = re.sub(r'[^a-zA-Z0-9_]', '_', sid)
                
                tid = str(e.get("target_id", "")).strip().lower()
                tid = re.sub(r'[^a-zA-Z0-9_]', '_', tid)
                
                rel = str(e.get("relationship", "RELATED_TO")).strip().upper()
                rel = re.sub(r'[^A-Z0-9_]', '_', rel)
                
                if not sid or not tid or not rel:
                    continue
                    
                edges.append(Edge(
                    source_id=sid,
                    target_id=tid,
                    relationship=rel,
                    properties={"source_metadata": source_meta}
                ))
                
            self.logger.info(f"Extracted {len(nodes)} nodes and {len(edges)} edges.")
            return {"nodes": nodes, "edges": edges}
            
        except Exception as e:
            self.logger.error(f"Error during fact extraction: {e}")
            return {"nodes": [], "edges": []}
            
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Attempt to extract json from the LLM output robustly."""
        # 1. Direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
            
        # 2. Markdown extraction ```json  ... ```
        json_pattern = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)
        match = json_pattern.search(text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
                
        # 3. Find first { and last }
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start:end+1])
            except json.JSONDecodeError:
                pass
                
        self.logger.warning("Failed to parse fact extraction JSON.")
        return {"nodes": [], "edges": []}
