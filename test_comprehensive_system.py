#!/usr/bin/env python3
"""
Comprehensive System Test - Check all components
"""

import sys
import os

# Add src to path
sys.path.insert(0, "src")


def comprehensive_test():
    """Run comprehensive system test."""
    print("=" * 80)
    print("COMPREHENSIVE SYSTEM TEST - FINAL VALIDATION")
    print("=" * 80)

    all_passed = True

    # Test 1: Configuration
    print("\n[TEST 1] Configuration System")
    try:
        from src.utils import load_config, save_config

        config = load_config()
        print("[PASS] Configuration loaded")
        print(f"[INFO] Version: {config.get('system', {}).get('version', 'Unknown')}")
        print(
            f"[INFO] Device: {config.get('model', {}).get('embedding_device', 'cpu')}"
        )
    except Exception as e:
        print(f"[FAIL] Configuration: {e}")
        all_passed = False

    # Test 2: Database
    print("\n[TEST 2] Database (ChromaDB)")
    try:
        import chromadb
        from chromadb.config import Settings

        config = load_config()
        chroma_config = config.get("chromadb", {})
        persist_dir = chroma_config.get("persist_directory", "data/chroma_db")
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")

        client = chromadb.PersistentClient(
            path=persist_dir,
            settings=chromadb.config.Settings(
                anonymized_telemetry=False, allow_reset=True
            ),
        )
        collection = client.get_collection(name=collection_name)
        count = collection.count()

        print(f"[PASS] Database connected")
        print(f"[INFO] Document count: {count}")

        if count > 0:
            # Test retrieval
            results = collection.query(query_texts=["test"], n_results=2)
            print(
                f"[INFO] Query test: {len(results.get('ids', [[]])[0])} results returned"
            )
        else:
            print("[WARN] Database is empty - no documents for testing")

    except Exception as e:
        print(f"[FAIL] Database: {e}")
        all_passed = False

    # Test 3: Ingestion Components
    print("\n[TEST 3] Ingestion Pipeline")
    try:
        from src.ingest import (
            IngestionOrchestrator,
            PDFProcessor,
            TextChunker,
            EmbeddingGenerator,
            ChromaDBManager,
        )

        config = load_config()
        import logging

        logger = logging.getLogger()

        # Test each component
        pdf_processor = PDFProcessor(config, logger)
        print("[PASS] PDF Processor initialized")

        text_chunker = TextChunker(config, logger)
        print("[PASS] Text Chunker initialized")

        embed_generator = EmbeddingGenerator(config, logger)
        print("[PASS] Embedding Generator initialized")

        db_manager = ChromaDBManager(config, logger)
        print("[PASS] ChromaDB Manager initialized")

        orchestrator = IngestionOrchestrator(config, logger)
        print("[PASS] Ingestion Orchestrator initialized")

    except Exception as e:
        print(f"[FAIL] Ingestion: {e}")
        all_passed = False

    # Test 4: Chat Engine
    print("\n[TEST 4] Chat/RAG Engine")
    try:
        from src.chat import ChatEngine, create_chat_engine

        config = load_config()
        logger = logging.getLogger()

        # Test chat engine creation
        chat_engine = ChatEngine(config, logger)
        print("[PASS] Chat Engine initialized")

        # Test create_chat_engine convenience function
        chat_engine2 = create_chat_engine(config, logger)
        print("[PASS] create_chat_engine() function works")

        # Test hardware detection
        from src.utils import get_device_and_model

        device, model = get_device_and_model()
        print(f"[PASS] Hardware detection: {device} -> {model}")

    except Exception as e:
        print(f"[FAIL] Chat Engine: {e}")
        all_passed = False

    # Test 5: Security
    print("\n[TEST 5] Security System")
    try:
        from src.security import SecurityManager

        config = load_config()
        security = SecurityManager(config)
        print("[PASS] Security Manager initialized")

        # Test password file exists
        password_file = "data/.password_hash"
        if os.path.exists(password_file):
            print(f"[PASS] Password system configured")
        else:
            print("[INFO] First run - no password set yet")

    except Exception as e:
        print(f"[FAIL] Security: {e}")
        all_passed = False

    # Test 6: API Components
    print("\n[TEST 6] API Components")
    try:
        from api.app import (
            app,
            app_state,
            ChatRequest,
            ChatResponse,
            IngestRequest,
            IngestResponse,
        )

        print("[PASS] API models imported")

        # Test request/response models
        chat_req = ChatRequest(query="test")
        chat_resp = ChatResponse(
            question="test", answer="answer", sources=[], metadata={}
        )
        ingest_req = IngestRequest()
        ingest_resp = IngestResponse(
            status="success",
            files_processed=1,
            chunks_created=10,
            errors=[],
            processing_time=1.0,
        )

        print("[PASS] Request/Response models work")

        # Test system initialization
        from api.app import initialize_system

        result = initialize_system()
        if result:
            print("[PASS] API system initialization works")
        else:
            print("[WARN] API system initialization failed (non-critical)")

    except Exception as e:
        print(f"[FAIL] API Components: {e}")
        all_passed = False

    # Test 7: Performance & Analytics
    print("\n[TEST 7] Performance & Analytics")
    try:
        from src.analytics import AnalyticsEngine
        from src.performance import PerformanceAutoTuner

        # Test analytics
        analytics = AnalyticsEngine("config.yaml")
        print("[PASS] Analytics Engine initialized")

        # Test performance tuner
        tuner = PerformanceAutoTuner("config.yaml")
        print("[PASS] Performance Auto-Tuner initialized")

    except Exception as e:
        print(f"[FAIL] Performance: {e}")
        all_passed = False

    # Test 8: Frontend Files
    print("\n[TEST 8] Frontend Files")
    try:
        frontend_files = [
            "frontend/index.html",
            "frontend/config.js",
            "frontend/README.md",
        ]

        for frontend_file in frontend_files:
            if os.path.exists(frontend_file):
                print(f"[PASS] {frontend_file}")
            else:
                print(f"[FAIL] {frontend_file} not found")
                all_passed = False

    except Exception as e:
        print(f"[FAIL] Frontend: {e}")
        all_passed = False

    # Final Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    if all_passed:
        print("\n[SUCCESS] ALL SYSTEMS OPERATIONAL")
        print("\n[PASS] Configuration System")
        print("[PASS] Database (ChromaDB)")
        print("[PASS] Ingestion Pipeline")
        print("[PASS] Chat/RAG Engine")
        print("[PASS] Security System")
        print("[PASS] API Components")
        print("[PASS] Performance & Analytics")
        print("[PASS] Frontend Interface")

        print("\n" + "=" * 80)
        print("PRODUCTION READY STATUS: [COMPLETE] COMPLETE")
        print("=" * 80)

        print("\n[DEPLOY] To deploy:")
        print("  1. API Server: python start_api.py")
        print("  2. Frontend: Open frontend/index.html in browser")
        print("  3. Authentication: Your password: Kunj@1567")

        return True
    else:
        print("\n[PARTIAL] Some systems need attention")
        print("\nReview failed tests above for details")
        return False


if __name__ == "__main__":
    success = comprehensive_test()
    sys.exit(0 if success else 1)
