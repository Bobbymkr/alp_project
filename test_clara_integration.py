"""
CLARA End-to-End Integration Test
Quick verification of CLARA integration working properly
"""

import os
import sys
import tempfile
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.utils import load_config, setup_logging_advanced
from src.ingest import CLARADeepCompressor, IngestionOrchestrator
from src.chat import ChatEngine
from src.analytics import AnalyticsEngine


def test_clara_e2e():
    """Test CLARA end-to-end functionality."""
    print("CLARA End-to-End Integration Test")
    print("=" * 50)

    # Load configuration
    config = load_config()
    logger = setup_logging_advanced(config)

    # Enable CLARA for testing
    if "clara" not in config:
        config["clara"] = {}
    config["clara"]["enabled"] = True
    config["clara"]["cpu_fallback_enabled"] = True
    config["clara"]["compression_threshold"] = 2000

    print("1. Testing CLARA Compression...")
    try:
        compressor = CLARADeepCompressor(config, logger)

        # Test text compression
        test_text = """
        CLARA (Continuous Latent Reasoning) represents a breakthrough in handling large document contexts.
        Traditional RAG systems struggle with context window limitations, typically managing only 
        10-20 pages before performance degrades. CLARA solves this through intelligent text 
        compression into dense memory tokens that preserve semantic meaning while dramatically reducing
        context requirements. This enables processing of 50+ page documents seamlessly.
        """

        # Test compression
        memory_tokens = compressor.compress_text_deep(test_text)

        if memory_tokens:
            print(
                f"   Compression: PASS ({len(test_text)} chars -> {len(memory_tokens)} tokens)"
            )
        else:
            print("   Compression: FAIL (No memory tokens generated)")
            return False

    except Exception as e:
        print(f"   Compression: ERROR ({str(e)})")
        return False

    print("\n2. Testing Dual Collection System...")
    try:
        from src.ingest import ChromaDBManager

        chroma_manager = ChromaDBManager(config, logger)
        chroma_manager.initialize_collection()

        # Test collection selection logic
        short_text = "Short"
        long_text = "A" * 3000

        use_deep_short = chroma_manager.should_use_deep_collection(len(short_text))
        use_deep_long = chroma_manager.should_use_deep_collection(len(long_text))

        if not use_deep_short and use_deep_long:
            print("   Collection Selection: PASS")
        else:
            print(
                f"   Collection Selection: FAIL (short:{use_deep_short}, long:{use_deep_long})"
            )
            return False

    except Exception as e:
        print(f"   Collection System: ERROR ({str(e)})")
        return False

    print("\n3. Testing Smart Retrieval...")
    try:
        chat_engine = ChatEngine(config, logger)

        # Test query analysis
        simple_query = "What is the company name?"
        complex_query = "Compare the advantages of CLARA vs traditional RAG systems"

        simple_deep = chat_engine._should_use_deep_mode(simple_query)
        complex_deep = chat_engine._should_use_deep_mode(complex_query)

        if not simple_deep and complex_deep:
            print("   Smart Retrieval Logic: PASS")
        else:
            print(
                f"   Smart Retrieval Logic: FAIL (simple:{simple_deep}, complex:{complex_deep})"
            )
            return False

    except Exception as e:
        print(f"   Smart Retrieval: ERROR ({str(e)})")
        return False

    print("\n4. Testing Analytics Integration...")
    try:
        analytics = AnalyticsEngine("config.yaml", logger)
        health_data = analytics.get_system_health()

        clara_fields = [
            "clara_enabled",
            "context_length_tokens",
            "deep_collection_count",
        ]
        missing_fields = [field for field in clara_fields if field not in health_data]

        if not missing_fields:
            print("   Analytics Integration: PASS")
        else:
            print(f"   Analytics Integration: FAIL (Missing: {missing_fields})")
            return False

    except Exception as e:
        print(f"   Analytics Integration: ERROR ({str(e)})")
        return False

    print("\n5. Testing Performance...")
    try:
        # Test compression performance
        start_time = time.time()
        memory_tokens = compressor.compress_text_deep(test_text)
        compression_time = time.time() - start_time

        if compression_time < 60:  # Should complete within 1 minute
            print(f"   Performance: PASS ({compression_time:.2f}s)")
        else:
            print(f"   Performance: SLOW ({compression_time:.2f}s)")
            # Still pass but warn

    except Exception as e:
        print(f"   Performance: ERROR ({str(e)})")
        return False

    print("\n" + "=" * 50)
    print("CLARA Integration Test: PASS")
    print("All core CLARA features are working correctly!")
    return True


def create_test_document():
    """Create a simple test document for ingestion testing."""
    test_content = """
    CLARA Integration Test Document
    
    This document serves as test data for verifying CLARA functionality.
    It contains multiple paragraphs that should be processed through the
    deep compression pipeline and stored as memory tokens.
    
    Key test points:
    1. Text extraction from this content
    2. Chunking into manageable pieces
    3. Compression into dense memory tokens
    4. Storage in dual ChromaDB collections
    5. Retrieval using smart routing logic
    
    Expected behavior:
    - Short queries should use standard collection (fast)
    - Complex queries should use deep collection (comprehensive)
    - Performance should remain acceptable on both CPU and GPU
    """

    # Create temporary test file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(test_content)
        return f.name


def test_clara_e2e_pytest():
    assert test_clara_e2e() is True


if __name__ == "__main__":
    success = test_clara_e2e()

    if success:
        print("\n" + "=" * 50)
        print("CLARA is ready for production use!")
        print("Next steps:")
        print("1. Ingest some large documents (>10 pages)")
        print("2. Test both simple and complex queries")
        print("3. Monitor performance via analytics dashboard")
        print("4. Adjust thresholds based on usage patterns")
    else:
        print("\n" + "=" * 50)
        print("CLARA integration needs attention.")
        print("Check logs for specific error details.")

    sys.exit(0 if success else 1)
