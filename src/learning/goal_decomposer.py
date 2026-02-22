"""
Goal Decomposer for the ALP.

Breaks down high-level learning goals into sub-topics and generates 
multi-perspective search recommendations (e.g., foundational, critical).

Author: Anika (Lead Backend Engineer)
Phase: 3 — Agent Loop
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from src.chat.generator import create_generator


class GoalDecomposer:
    """Uses Ollama to recursively break down a learning topic."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.generator = create_generator(config, logger)
        
        if not self.generator.initialize():
            self.logger.error("Decomposer failed to initialize the LLM generator.")

        self.system_prompt = """You are an objective curriculum designer.
Given a topic, break it down into exactly 3-5 sub-topics that cover its foundational, 
mechanistic, and critical aspects. Output ONLY a JSON array of strings. Do not include markdown.

Example:
["History of Topic X", "Core Components of Topic X", "Limitations of Topic X"]
"""

    def decompose(self, topic: str) -> List[str]:
        """Decompose a topic into a list of sub-topics."""
        if not topic or len(topic.strip()) == 0:
            return []
            
        prompt = f"Decompose this topic: '{topic}'"
        
        try:
            if hasattr(self.generator, "generate_answer"):
                response = self.generator.generate_answer(
                    prompt=prompt,
                    system_prompt=self.system_prompt
                )
            else:
                self.logger.error("Generator missing generate_answer method.")
                return [f"Fundamentals of {topic}"]
                
            return self._parse_json_list(response, default=[f"Fundamentals of {topic}"])
            
        except Exception as e:
            self.logger.error(f"Error decomposing goal: {e}")
            return [f"Introduction to {topic}", f"Advanced {topic}"]

    def generate_recommendations(self, sub_topics: List[str]) -> List[Dict[str, Any]]:
        """Generate search queries for each sub-topic from multiple perspectives."""
        recommendations = []
        
        for topic in sub_topics:
            # Foundational Perspective
            recommendations.append({
                "sub_topic": topic,
                "perspective": "Foundational",
                "query": f"Introduction and explanation of {topic}"
            })
            
            # Advancing/Critical Perspective
            recommendations.append({
                "sub_topic": topic,
                "perspective": "Critical",
                "query": f"Criticisms, limitations, and alternatives to {topic}"
            })
            
        return recommendations
        
    def _parse_json_list(self, text: str, default: List[str]) -> List[str]:
        """Extract a JSON array from LLM string output."""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
            
        # Try to find array brackets
        match = re.search(r'\[(.*?)\]', text, re.DOTALL)
        if match:
            try:
                # Add brackets back to matched content
                array_str = f"[{match.group(1)}]"
                return json.loads(array_str)
            except json.JSONDecodeError:
                pass
                
        self.logger.warning(f"Could not parse decomposition output: {text}")
        return default
