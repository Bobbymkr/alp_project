"""
Evaluator Module for ALP.

Orchestrates graph-based evaluations and generates questions 
to test the system's understanding of a domain.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 5 — Evaluation
"""

import logging
from typing import Any, Dict, List, Optional

from src.chat.generator import create_generator
from src.learning.knowledge_graph import KnowledgeGraphProvider


class Evaluator:
    """Evaluates the system's ability to answer questions about a domain."""

    def __init__(self, config: Dict[str, Any], kg_provider: KnowledgeGraphProvider, logger: logging.Logger):
        self.config = config
        self.kg = kg_provider
        self.logger = logger
        
        self.generator = create_generator(config, logger)
        if not self.generator.initialize():
            self.logger.warning("Evaluator generator failed to initialize.")

    def generate_evaluation_questions(self, domain_filter: Optional[str] = None, count: int = 5) -> List[str]:
        """
        Scan the graph for key nodes in the domain and generate 
        challenging questions to test the synthesis engine.
        """
        self.logger.info(f"Generating {count} evaluation questions for {domain_filter or 'global'}")
        
        if not self.kg.is_connected():
            return ["What is the main topic of the ingested documents?"]
            
        # Get random/central nodes
        # Simulated central entities
        entities = ["Entity A", "Entity B"] 
        
        sys_prompt = f"Generate {count} distinct, challenging questions about the following entities. Output only a numbered list."
        prompt = "Entities: " + ", ".join(entities)
        
        questions = []
        try:
            if hasattr(self.generator, "generate_answer"):
                response = self.generator.generate_answer(prompt, sys_prompt)
                
                # Parse numbered list
                for line in response.split("\n"):
                    line = line.strip()
                    if line and line[0].isdigit() and ". " in line:
                        q = line.split(". ", 1)[1]
                        questions.append(q)
                        
            if not questions:
                return [f"Explain the relationship between {entities[0]} and {entities[1]}."]
        except Exception as e:
            self.logger.error(f"Failed to generate questions: {e}")
            return ["What are the key concepts in this domain?"]
            
        return questions[:count]

    def evaluate_answer(self, question: str, generated_answer: str, reference_context: str) -> Dict[str, Any]:
        """
        Grade a generated answer against the known reference context.
        """
        sys_prompt = """You are an objective grader. 
        Evaluate the answer strictly based on the provided reference context.
        Output ONLY a JSON payload with:
        {"score": float between 0 and 1, "feedback": "brief reasoning"}
        """
        
        prompt = f"Question: {question}\n\nReference: {reference_context}\n\nAnswer: {generated_answer}"
        
        try:
            if hasattr(self.generator, "generate_answer"):
                response = self.generator.generate_answer(prompt, sys_prompt)
                import json
                
                # Naive JSON extract
                import re
                match = re.search(r'\{.*\}', response.replace('\n', ' '))
                if match:
                    return json.loads(match.group(0))
        except Exception as e:
            self.logger.error(f"Failed to evaluate answer: {e}")
            
        return {"score": 0.0, "feedback": "Evaluation failed or formatting error."}
