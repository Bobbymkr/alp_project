"""
LangGraph Orchestrator for ALP Learning Goals.

Defines the state graph for autonomous learning:
Goal -> Decompose -> Recommend -> Await -> Process -> Assess -> (Loop or Done)

Author: Anika (Lead Backend Engineer)
Phase: 3 — Agent Loop
"""

import logging
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.chat.generator import create_generator


class LearningState(TypedDict):
    """The state maintained throughout the learning agent's graph."""
    goal_id: str
    topic: str
    status: str
    sub_topics: List[str]
    recommendations: List[Dict[str, Any]]
    sources_collected: List[Dict[str, Any]]
    processed_files: List[str]
    readiness_score: float
    feedback: str
    error: Optional[str]


class AgentGraph:
    """Orchestrates the autonomous learning loop using LangGraph."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger, decomposer: Any = None):
        self.config = config
        self.logger = logger
        
        # We inject decomposer or instantiate a default (for Phase 3 decoupling)
        self.decomposer = decomposer
        
        # Initialize the checkpointer for persistence/recovery
        self.memory = MemorySaver()
        
        # Build the graph
        self.graph = self._build_graph()

    def _build_graph(self):
        """Construct the LangGraph nodes and edges."""
        workflow = StateGraph(LearningState)

        # Add Nodes
        workflow.add_node("set_goal", self.node_set_goal)
        workflow.add_node("decompose_goal", self.node_decompose_goal)
        workflow.add_node("recommend_sources", self.node_recommend_sources)
        workflow.add_node("await_sources", self.node_await_sources)
        workflow.add_node("process_sources", self.node_process_sources)
        workflow.add_node("assess_readiness", self.node_assess_readiness)

        # Add Edges
        workflow.set_entry_point("set_goal")
        workflow.add_edge("set_goal", "decompose_goal")
        workflow.add_edge("decompose_goal", "recommend_sources")
        workflow.add_edge("recommend_sources", "await_sources")
        
        # From await_sources, it normally waits for user, but once provided it goes to process
        workflow.add_edge("await_sources", "process_sources")
        workflow.add_edge("process_sources", "assess_readiness")

        # Conditional Edge after processing
        workflow.add_conditional_edges(
            "assess_readiness",
            self.route_after_assessment,
            {
                "continue_learning": "recommend_sources",
                "goal_achieved": END
            }
        )

        return workflow.compile(checkpointer=self.memory)

    def route_after_assessment(self, state: LearningState) -> str:
        """Decide whether to loop back for more learning or finish."""
        score = state.get("readiness_score", 0.0)
        
        if score >= 0.8:  # 80% readiness threshold
            return "goal_achieved"
        else:
            return "continue_learning"

    # ──────────────────────────────────────────────
    # Node Implementations
    # ──────────────────────────────────────────────

    def node_set_goal(self, state: LearningState) -> Dict[str, Any]:
        """Initialize the learning goal."""
        self.logger.info(f"Setting goal: {state['topic']}")
        return {"status": "goal_set", "error": None}

    def node_decompose_goal(self, state: LearningState) -> Dict[str, Any]:
        """Break down the main topic into sub-topics."""
        self.logger.info(f"Decomposing goal: {state['topic']}")
        
        try:
            if self.decomposer:
                sub_topics = self.decomposer.decompose(state["topic"])
            else:
                # Fallback mock for testing Phase 3 isolated
                sub_topics = [f"Fundamentals of {state['topic']}", f"Advanced {state['topic']}"]
                
            return {"status": "decomposed", "sub_topics": sub_topics}
        except Exception as e:
            self.logger.error(f"Failed to decompose goal: {e}")
            return {"status": "error", "error": str(e), "sub_topics": [state["topic"]]}

    def node_recommend_sources(self, state: LearningState) -> Dict[str, Any]:
        """Recommend specific types of sources needed for the sub-topics."""
        self.logger.info("Recommending sources for multi-perspective learning.")
        
        try:
            sub_topics = state.get("sub_topics", [])
            recommendations = []
            
            # Simple fallback recommendations
            for idx, topic in enumerate(sub_topics):
                recommendations.append({
                    "topic": topic,
                    "perspective": "Foundational",
                    "query": f"Introduction to {topic}"
                })
                
                # Add advanced/critical perspective for later topics
                if idx > 0:
                    recommendations.append({
                        "topic": topic,
                        "perspective": "Critical",
                        "query": f"Criticisms and limitations of {topic}"
                    })

            return {"status": "recommending", "recommendations": recommendations}
        except Exception as e:
            self.logger.error(f"Failed to recommend sources: {e}")
            return {"status": "error", "error": str(e)}

    def node_await_sources(self, state: LearningState) -> Dict[str, Any]:
        """
        Wait for sources to be provided (either by user or automated scraper).
        In a real run, execution might pause here via an interrupter if implemented.
        """
        self.logger.info("Awaiting sources ingestion.")
        return {"status": "awaiting_sources"}

    def node_process_sources(self, state: LearningState) -> Dict[str, Any]:
        """Process the collected sources (delegates to LearningProcessor)."""
        self.logger.info("Processing collected sources.")
        sources = state.get("sources_collected", [])
        
        if not sources:
            self.logger.warning("No sources to process.")
            return {"status": "processed", "processed_files": state.get("processed_files", [])}
            
        processed = state.get("processed_files", []).copy()
        
        for source in sources:
            filename = source.get("filename", "unknown")
            if filename not in processed:
                # In full integration, this calls LearningProcessor.process_document()
                self.logger.info(f"Processed file: {filename}")
                processed.append(filename)
                
        return {
            "status": "processed", 
            "processed_files": processed,
            "sources_collected": [] # Clear queue after processing
        }

    def node_assess_readiness(self, state: LearningState) -> Dict[str, Any]:
        """Evaluate if the engine has mastered the topic based on ingested graphs."""
        self.logger.info("Assessing domain readiness.")
        
        processed_count = len(state.get("processed_files", []))
        sub_topics_count = len(state.get("sub_topics", []))
        
        if sub_topics_count == 0:
            return {"status": "assessed", "readiness_score": 1.0, "feedback": "No subtopics to learn."}
            
        # Simple heuristic for isolated testing:
        # Every 2 files processed = 1 subtopic mastered
        score = min(1.0, (processed_count / 2) / sub_topics_count)
        
        return {
            "status": "assessed",
            "readiness_score": score,
            "feedback": f"Ready: {score*100:.0f}%. Processed {processed_count} files for {sub_topics_count} subtopics."
        }

    # ──────────────────────────────────────────────
    # Execution Helpers
    # ──────────────────────────────────────────────

    def start_learning(self, goal_id: str, topic: str) -> Dict[str, Any]:
        """Start a new learning loop."""
        initial_state: LearningState = {
            "goal_id": goal_id,
            "topic": topic,
            "status": "initialized",
            "sub_topics": [],
            "recommendations": [],
            "sources_collected": [],
            "processed_files": [],
            "readiness_score": 0.0,
            "feedback": "",
            "error": None
        }
        
        config = {"configurable": {"thread_id": goal_id}}
        
        # Execute until it hits await_sources (which we treat as a logical pause here)
        result = self.graph.invoke(initial_state, config=config)
        return result

    def provide_sources(self, goal_id: str, new_sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Provide sources to a waiting graph and resume execution."""
        config = {"configurable": {"thread_id": goal_id}}
        
        # Get current state
        state_snapshot = self.graph.get_state(config)
        
        if not state_snapshot or not state_snapshot.values:
            self.logger.error(f"No active session for goal {goal_id}")
            return {}
            
        current_state = state_snapshot.values
        
        # Append new sources
        existing_sources = current_state.get("sources_collected", [])
        updated_sources = existing_sources + new_sources
        
        # Update state manually
        self.graph.update_state(config, {"sources_collected": updated_sources})
        
        # Resume execution
        result = self.graph.invoke(None, config=config)
        return result
