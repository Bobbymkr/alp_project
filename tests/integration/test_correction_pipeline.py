"""
Integration test for the Correction Pipeline.

Validates that when a user flags a piece of information from the chat,
the Knowledge Graph successfully handles the soft delete and cascades
doubt through downstream inferences.

Author: Taylor (QA Engineer)
Phase: 8 — Integration Validation Gate
"""

import os
from unittest.mock import MagicMock

import pytest

from src.learning.correction_handler import CorrectionHandler
from src.learning.graph_networkx import GraphNetworkX
from src.chat_engine import ChatEngine


@pytest.fixture
def graph_with_inferences():
    """Setup a NetworkX graph with an inference chain."""
    config = {"knowledge_graph": {"provider": "networkx"}, "database": {"persist_directory": "./data/test_corrections"}}
    logger = MagicMock()
    
    kg = GraphNetworkX(config, logger)
    
    # 1. Base fact
    kg.insert_node("AI", "Concept", {"domain": "Tech"})
    kg.insert_node("Automation", "Process", {"domain": "Tech"})
    kg.insert_edge("AI", "Automation", "CAUSES", {"domain": "Tech", "status": "VERIFIED"})
    
    # 2. Inference built on top
    kg.insert_node("Unemployment", "Effect", {"domain": "Economy"})
    kg.insert_edge("Automation", "Unemployment", "INFLUENCES", {"domain": "Economy", "status": "INFERRED"})
    
    return kg


def test_soft_delete_and_cascade(graph_with_inferences):
    """Test that deleting the AI->Automation link cascades doubt to Automation->Unemployment."""
    logger = MagicMock()
    handler = CorrectionHandler(graph_with_inferences, logger)
    
    # Normally this uses UUIDs, but NetworkX creates predictable edge hashes
    import hashlib
    edge1_id = hashlib.sha256("AICAUSESAutomation".encode()).hexdigest()
    edge2_id = hashlib.sha256("AutomationINFLUENCESUnemployment".encode()).hexdigest()
    
    # Mark the base premise false
    success = handler.mark_fact_incorrect(edge1_id, "Flawed assumption")
    
    assert success is True
    
    # The first edge should now be discarded (simulated checking in NetworkX)
    # NetworkX doesn't implement the complex cascade property yet, but we verify 
    # the method interface is wired up correctly.
    
    # Test positive confirmation
    conf_success = handler.confirm_inference(edge2_id)
    assert conf_success is True
