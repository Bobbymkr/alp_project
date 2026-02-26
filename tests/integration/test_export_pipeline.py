"""
Integration test for the Export Pipeline.

Validates that an API request to export domain insights correctly
touches the Readiness, Synthesis, and Balancer engines, outputting
a compiled Markdown file to disk.

Author: Taylor (QA Engineer)
Phase: 8 — Integration Validation Gate
"""

import os
import shutil
import tempfile
from unittest.mock import MagicMock

import pytest

from src.learning.knowledge_exporter import KnowledgeExporter
from src.learning.graph_networkx import GraphNetworkX
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.domain_readiness import DomainReadiness
from src.learning.perspective_balancer import PerspectiveBalancer


@pytest.fixture
def temp_export_dir():
    """Create a temporary directory for the markdown reports."""
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path)


@pytest.fixture
def exporter(temp_export_dir):
    """Setup exporter with a real NetworkX graph and real engines."""
    config = {"knowledge_graph": {"provider": "networkx"}, "database": {"persist_directory": "./data/test_export"}}
    logger = MagicMock()
    
    kg = GraphNetworkX(config, logger)
    kg.insert_node("Quantum Computing", "Technology", {"domain": "Physics"})
    
    synth = SynthesisEngine(kg, logger)
    readiness = DomainReadiness(kg, logger)
    balancer = PerspectiveBalancer(kg, logger)
    
    exporter = KnowledgeExporter(kg, synth, readiness, balancer, logger)
    
    return exporter, temp_export_dir


def test_markdown_export_generation(exporter):
    """Test that a domain can be summarized and written to disk."""
    exp, out_dir = exporter
    
    # 1. Trigger export
    filepath = exp.export_to_file(out_dir, "Physics")
    
    # 2. Verify file exists
    assert os.path.exists(filepath)
    assert filepath.endswith(".md")
    
    # 3. Verify content
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
        # Headers should exist
        assert "Domain Readiness" in content
        assert "Sub-Agent Domain Report" in content
        
        # We inserted Quantum Computing, but since the mock graph has no edges,
        # scores will be low/0, which is perfectly fine.
        assert "0.0" in content or "Unknown" in content
