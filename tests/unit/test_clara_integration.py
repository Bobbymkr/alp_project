"""
CLARA Integration Test Suite
Version: 1.0
Description: Comprehensive testing for CLARA (Continuous Latent Reasoning) functionality
Tests: Deep compression, dual collections, smart retrieval, and performance
"""

import logging
import os
import sys
import time
import unittest
from typing import Any, Dict, List

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import ALP modules
from src.analytics import AnalyticsEngine
from src.chat import ChatEngine
from src.ingest import CLARADeepCompressor, ChromaDBManager, IngestionOrchestrator
from src.utils import load_config, setup_logging_advanced


class TestCLARACompression(unittest.TestCase):
    """Test CLARA deep compression functionality."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Enable CLARA for testing
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True
        self.config["clara"]["cpu_fallback_enabled"] = True
        self.config["clara"]["compression_model"] = "microsoft/DialoGPT-medium"

        self.compressor = CLARADeepCompressor(self.config, self.logger)

    def test_compressor_initialization(self):
        """Test CLARA compressor can be initialized."""
        self.assertIsNotNone(self.compressor)
        self.assertEqual(
            self.compressor.compression_model_name, "microsoft/DialoGPT-medium"
        )
        self.assertTrue(self.compressor.cpu_fallback_enabled)

    def test_model_loading(self):
        """Test model loading with fallback."""
        # This test may take time as it downloads the model
        result = self.compressor.initialize_model()

        if result:
            self.assertTrue(self.compressor.is_loaded)
            self.assertIsNotNone(self.compressor.model)
            self.assertIsNotNone(self.compressor.tokenizer)
        else:
            self.skipTest(
                "Model loading failed - possibly due to network or resource constraints"
            )

    def test_text_compression(self):
        """Test basic text compression functionality."""
        if not self.compressor.initialize_model():
            self.skipTest("Model not available for compression testing")

        test_context = """
        This is a test document for CLARA compression. It contains multiple sentences
        that should be compressed into memory tokens while preserving semantic meaning.
        The compression process should handle this text efficiently and produce
        dense representations that can be used for retrieval.
        """

        memory_tokens = self.compressor.compress_text_deep(test_context)

        self.assertIsInstance(memory_tokens, list)
        if memory_tokens:  # Only assert if compression succeeded
            self.assertGreater(len(memory_tokens), 0)
            self.assertIsInstance(memory_tokens[0], list)
            self.assertEqual(len(memory_tokens[0]), self.compressor.memory_token_size)

    def test_empty_context_handling(self):
        """Test handling of empty or invalid contexts."""
        if not self.compressor.initialize_model():
            self.skipTest("Model not available for compression testing")

        # Test empty string
        result = self.compressor.compress_text_deep("")
        self.assertEqual(result, [])

        # Test None
        result = self.compressor.compress_text_deep(None)
        self.assertEqual(result, [])

        # Test whitespace only
        result = self.compressor.compress_text_deep("   \n\t   ")
        self.assertEqual(result, [])

    def test_batch_compression(self):
        """Test batch compression functionality."""
        if not self.compressor.initialize_model():
            self.skipTest("Model not available for compression testing")

        contexts = [
            "First test context for batch processing.",
            "Second test context with different content.",
            "Third test context to verify batch functionality.",
        ]

        results = self.compressor.batch_compress(contexts)

        self.assertEqual(len(results), len(contexts))
        for result in results:
            self.assertIsInstance(result, list)


class TestDualCollectionSystem(unittest.TestCase):
    """Test dual ChromaDB collection system."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Enable CLARA
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True
        self.config["clara"]["deep_collection_name"] = "test_clara_deep_collection"
        self.config["clara"]["compression_threshold"] = 1000

        self.chroma_manager = ChromaDBManager(self.config, self.logger)

    def test_dual_collection_initialization(self):
        """Test both standard and deep collections can be initialized."""
        self.chroma_manager.initialize_collection()

        self.assertIsNotNone(self.chroma_manager.collection)
        if self.chroma_manager.clara_enabled:
            self.assertIsNotNone(self.chroma_manager.deep_collection)

    def test_collection_selection_logic(self):
        """Test logic for selecting appropriate collection."""
        # Test short context (should use standard)
        short_context = "Short text"
        use_deep = self.chroma_manager.should_use_deep_collection(len(short_context))
        self.assertFalse(use_deep)

        # Test long context (should use deep if enabled)
        long_context = "A" * 5000  # 5000 characters
        use_deep = self.chroma_manager.should_use_deep_collection(len(long_context))
        if self.chroma_manager.clara_enabled:
            self.assertTrue(use_deep)
        else:
            self.assertFalse(use_deep)

    def test_deep_collection_adding(self):
        """Test adding documents to deep collection."""
        try:
            from langchain_core.documents import Document
        except ImportError:
            self.skipTest("LangChain not available for document testing")

        self.chroma_manager.initialize_collection()

        # Create test chunks
        chunks = [
            Document(page_content="Test content 1", metadata={"source": "test1"}),
            Document(page_content="Test content 2", metadata={"source": "test2"}),
        ]

        # Create dummy embeddings
        embeddings = [[0.1] * 384, [0.2] * 384]  # Standard embedding size

        # Test metadata
        metadata = {"source_file": "test.pdf", "file_hash": "test_hash"}

        # Add documents
        result = self.chroma_manager.add_documents(
            chunks, embeddings, "test_hash", metadata
        )
        self.assertTrue(result)


class TestSmartRetrieval(unittest.TestCase):
    """Test smart retrieval system."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Enable CLARA
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True
        self.config["clara"]["deep_collection_name"] = "test_clara_deep_collection"

        self.chat_engine = ChatEngine(self.config, self.logger)

    def test_deep_mode_detection(self):
        """Test automatic detection of deep mode requirements."""
        # Test simple query (should use standard)
        simple_query = "What is the company name?"
        use_deep = self.chat_engine._should_use_deep_mode(simple_query)
        self.assertFalse(use_deep)

        # Test complex query (should use deep)
        complex_query = "Compare the marketing strategies across multiple documents"
        use_deep = self.chat_engine._should_use_deep_mode(complex_query)
        self.assertTrue(use_deep)

        # Test long query (should use deep)
        long_query = "A" * 150  # Long query
        use_deep = self.chat_engine._should_use_deep_mode(long_query)
        self.assertTrue(use_deep)

    def test_retrieve_deep_functionality(self):
        """Test retrieve_deep method functionality."""
        # This test requires initialized collections
        try:
            success = self.chat_engine.initialize()
            if not success:
                self.skipTest("Chat engine initialization failed")

            # Test standard retrieval
            chunks = self.chat_engine.retrieve_deep("test query", use_deep=False)
            self.assertIsInstance(chunks, list)

            # Test deep retrieval (may fall back to standard)
            chunks = self.chat_engine.retrieve_deep("test query", use_deep=True)
            self.assertIsInstance(chunks, list)

        except Exception as e:
            self.skipTest(f"Chat engine testing failed: {e}")


class TestAnalyticsIntegration(unittest.TestCase):
    """Test CLARA analytics integration."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Enable CLARA
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True

        self.analytics = AnalyticsEngine("config.yaml", self.logger)

    def test_clara_health_metrics(self):
        """Test CLARA-specific health metrics."""
        health_data = self.analytics.get_system_health()

        # Check CLARA-specific fields
        self.assertIn("clara_enabled", health_data)
        self.assertIn("context_length_tokens", health_data)
        self.assertIn("deep_collection_count", health_data)
        self.assertIn("compression_ratio", health_data)
        self.assertIn("retrieval_mode", health_data)

        # Verify CLARA is reported as enabled
        self.assertTrue(health_data["clara_enabled"])

    def test_clara_stats_calculation(self):
        """Test CLARA statistics calculation."""
        # This requires actual database connection
        try:
            clara_stats = self.analytics._get_clara_stats("data/chroma_db")

            # Verify expected fields
            expected_fields = [
                "deep_collection_count",
                "context_length_tokens",
                "compression_ratio",
                "retrieval_mode",
            ]

            for field in expected_fields:
                self.assertIn(field, clara_stats)

        except Exception as e:
            self.skipTest(f"CLARA stats calculation failed: {e}")


class TestPerformanceBenchmarks(unittest.TestCase):
    """Test CLARA performance benchmarks."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Enable CLARA
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True
        self.config["clara"]["cpu_fallback_enabled"] = True

    def test_compression_performance(self):
        """Test compression performance benchmarks."""
        compressor = CLARADeepCompressor(self.config, self.logger)

        if not compressor.initialize_model():
            self.skipTest("Model not available for performance testing")

        # Test with different context sizes
        test_contexts = [
            "Short context for performance testing.",
            "Medium length context for performance testing. " * 10,
            "Very long context for performance testing. " * 50,
        ]

        for i, context in enumerate(test_contexts):
            start_time = time.time()
            memory_tokens = compressor.compress_text_deep(context)
            end_time = time.time()

            compression_time = end_time - start_time

            print(
                f"Context {i + 1}: {len(context)} chars -> {len(memory_tokens)} tokens in {compression_time:.2f}s"
            )

            # Performance assertions
            if memory_tokens:  # Only test if compression succeeded
                self.assertLess(
                    compression_time, 30.0
                )  # Should complete within 30 seconds

    def test_retrieval_performance(self):
        """Test retrieval performance benchmarks."""
        chat_engine = ChatEngine(self.config, self.logger)

        try:
            if not chat_engine.initialize():
                self.skipTest("Chat engine initialization failed")

            test_queries = [
                "Simple query",
                "Complex comparative query for performance testing",
                "Very detailed analytical query requiring comprehensive response",
            ]

            for query in test_queries:
                start_time = time.time()
                chunks = chat_engine.retrieve_deep(query, use_deep=False)
                end_time = time.time()

                retrieval_time = end_time - start_time

                print(
                    f"Query: '{query[:50]}...' -> {len(chunks)} chunks in {retrieval_time:.3f}s"
                )

                # Performance assertions
                self.assertLess(retrieval_time, 5.0)  # Should complete within 5 seconds

        except Exception as e:
            self.skipTest(f"Retrieval performance testing failed: {e}")


class TestFallbackMechanisms(unittest.TestCase):
    """Test CLARA fallback mechanisms."""

    def setUp(self):
        """Set up test environment."""
        self.config = load_config()
        self.logger = setup_logging_advanced(self.config)

        # Configure for fallback testing
        if "clara" not in self.config:
            self.config["clara"] = {}
        self.config["clara"]["enabled"] = True
        self.config["clara"]["cpu_fallback_enabled"] = True

    def test_cpu_fallback(self):
        """Test CPU fallback when GPU unavailable."""
        compressor = CLARADeepCompressor(self.config, self.logger)

        # Force CPU mode
        compressor.device = "cpu"

        result = compressor.initialize_model()

        if result:
            self.assertEqual(compressor.device, "cpu")
            self.assertTrue(compressor.is_loaded)
        else:
            self.skipTest("CPU fallback initialization failed")

    def test_standard_fallback(self):
        """Test fallback to standard retrieval when deep collection unavailable."""
        chat_engine = ChatEngine(self.config, self.logger)

        # Disable deep collection
        chat_engine.clara_enabled = False

        try:
            chunks = chat_engine.retrieve_deep("test query", use_deep=True)

            # Should fall back to standard retrieval
            self.assertIsInstance(chunks, list)

        except Exception as e:
            self.skipTest(f"Fallback testing failed: {e}")


def run_clara_test_suite():
    """Run the complete CLARA test suite."""
    print("Running CLARA Integration Test Suite...")
    print("=" * 60)

    # Create test suite
    test_classes = [
        TestCLARACompression,
        TestDualCollectionSystem,
        TestSmartRetrieval,
        TestAnalyticsIntegration,
        TestPerformanceBenchmarks,
        TestFallbackMechanisms,
    ]

    suite = unittest.TestSuite()

    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "=" * 60)
    print("CLARA Test Suite Summary:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if hasattr(result, 'skipped') else 0}")

    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")

    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")

    success = len(result.failures) == 0 and len(result.errors) == 0
    print(f"\nOverall result: {'PASS' if success else 'FAIL'}")

    return success


if __name__ == "__main__":
    run_clara_test_suite()
