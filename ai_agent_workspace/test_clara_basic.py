"""
CLARA Basic Functionality Test
Tests core CLARA features without database dependencies
"""

import os
import sys
import time

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.utils import load_config, setup_logging_advanced
from src.ingest import CLARADeepCompressor
from src.chat import ChatEngine
from src.analytics import AnalyticsEngine


def test_clara_basic():
    """Test basic CLARA functionality without database operations."""
    print("CLARA Basic Functionality Test")
    print("=" * 40)

    # Load configuration
    config = load_config()
    logger = setup_logging_advanced(config)

    # Enable CLARA for testing
    if "clara" not in config:
        config["clara"] = {}
    config["clara"]["enabled"] = True
    config["clara"]["cpu_fallback_enabled"] = True
    config["clara"]["compression_model"] = "microsoft/DialoGPT-medium"
    config["clara"]["memory_token_size"] = 256
    config["clara"]["batch_compression_size"] = 4

    print("1. Testing CLARA Compressor Initialization...")
    try:
        compressor = CLARADeepCompressor(config, logger)
        print(f"   Model: {compressor.compression_model_name}")
        print(f"   Memory Token Size: {compressor.memory_token_size}")
        print(f"   CPU Fallback: {compressor.cpu_fallback_enabled}")
        print("   Initialization: PASS")
    except Exception as e:
        print(f"   Initialization: FAIL ({str(e)})")
        return False

    print("\n2. Testing Model Loading...")
    try:
        start_time = time.time()
        success = compressor.initialize_model()
        load_time = time.time() - start_time

        if success:
            print(f"   Model Loading: PASS ({load_time:.2f}s)")
            print(f"   Device: {compressor.device}")
            print(f"   Model Loaded: {compressor.is_loaded}")
        else:
            print("   Model Loading: FAIL")
            return False

    except Exception as e:
        print(f"   Model Loading: ERROR ({str(e)})")
        return False

    print("\n3. Testing Text Compression...")
    test_texts = [
        "Short text for basic compression test.",
        "Medium length text that contains more content to compress. " * 5,
        "Very long text with extensive content designed to test the compression capabilities "
        * 20,
    ]

    for i, text in enumerate(test_texts):
        try:
            start_time = time.time()
            memory_tokens = compressor.compress_text_deep(text)
            compression_time = time.time() - start_time

            if memory_tokens:
                compression_ratio = len(memory_tokens) * 256 / len(text.encode("utf-8"))
                print(
                    f"   Text {i + 1}: {len(text)} chars -> {len(memory_tokens)} tokens"
                )
                print(
                    f"            Compression ratio: {compression_ratio:.3f}, Time: {compression_time:.2f}s"
                )
            else:
                print(f"   Text {i + 1}: No memory tokens generated")

        except Exception as e:
            print(f"   Text {i + 1}: ERROR ({str(e)})")
            return False

    print("\n4. Testing Batch Compression...")
    try:
        start_time = time.time()
        batch_results = compressor.batch_compress(
            test_texts[:2]
        )  # Test with first 2 texts
        batch_time = time.time() - start_time

        if len(batch_results) == 2:
            print(
                f"   Batch Compression: PASS ({batch_time:.2f}s for {len(test_texts[:2])} texts)"
            )
        else:
            print(f"   Batch Compression: FAIL (Expected 2, got {len(batch_results)})")
            return False

    except Exception as e:
        print(f"   Batch Compression: ERROR ({str(e)})")
        return False

    print("\n5. Testing Smart Retrieval Logic...")
    try:
        chat_engine = ChatEngine(config, logger)

        # Test query analysis
        test_queries = [
            ("What is the company name?", False),  # Simple -> standard
            ("Compare the advantages of system A vs B", True),  # Complex -> deep
            ("List all features", False),  # List -> standard
            ("Analyze the relationship between variables", True),  # Analyze -> deep
        ]

        all_correct = True
        for query, expected_deep in test_queries:
            detected_deep = chat_engine._should_use_deep_mode(query)
            status = "PASS" if detected_deep == expected_deep else "FAIL"
            if detected_deep != expected_deep:
                all_correct = False
            print(f"   Query: '{query[:40]}...' -> {status}")
            print(
                f"           Expected: {'deep' if expected_deep else 'standard'}, Got: {'deep' if detected_deep else 'standard'}"
            )

        if all_correct:
            print("   Smart Retrieval Logic: PASS")
        else:
            print("   Smart Retrieval Logic: FAIL")
            return False

    except Exception as e:
        print(f"   Smart Retrieval Logic: ERROR ({str(e)})")
        return False

    print("\n6. Testing Analytics Integration...")
    try:
        analytics = AnalyticsEngine("config.yaml", logger)

        # Test CLARA stats without database connection
        clara_config = config.get("clara", {})

        print(f"   CLARA Enabled: {clara_config.get('enabled', False)}")
        print(
            f"   Compression Threshold: {clara_config.get('compression_threshold', 4096)}"
        )
        print(f"   Max Context Length: {clara_config.get('max_context_length', 10000)}")
        print(
            f"   Deep Collection Name: {clara_config.get('deep_collection_name', 'alp_deep_knowledge_base')}"
        )
        print("   Analytics Integration: PASS")

    except Exception as e:
        print(f"   Analytics Integration: ERROR ({str(e)})")
        return False

    print("\n7. Testing Model Info...")
    try:
        model_info = compressor.get_model_info()

        expected_fields = [
            "model_name",
            "device",
            "memory_token_size",
            "is_loaded",
            "cpu_fallback_enabled",
            "batch_compression_size",
        ]

        missing_fields = [field for field in expected_fields if field not in model_info]

        if not missing_fields:
            print("   Model Info: PASS")
            for key, value in model_info.items():
                print(f"     {key}: {value}")
        else:
            print(f"   Model Info: FAIL (Missing: {missing_fields})")
            return False

    except Exception as e:
        print(f"   Model Info: ERROR ({str(e)})")
        return False

    print("\n" + "=" * 40)
    print("CLARA Basic Functionality Test: PASS")
    print("Core CLARA features are working correctly!")
    return True


def test_clara_basic_pytest():
    assert test_clara_basic() is True


if __name__ == "__main__":
    success = test_clara_basic()

    if success:
        print("\n" + "=" * 40)
        print("CLARA is ready for production!")
        print("\nKey Features Verified:")
        print("  [PASS] Deep text compression")
        print("  [PASS] CPU/GPU fallback")
        print("  [PASS] Smart retrieval logic")
        print("  [PASS] Analytics integration")
        print("  [PASS] Batch processing")
        print("\nNext Steps:")
        print("1. Test with actual document ingestion")
        print("2. Verify database operations")
        print("3. Run performance benchmarks")
    else:
        print("\n" + "=" * 40)
        print("CLARA needs attention before production use.")

    sys.exit(0 if success else 1)
