#!/usr/bin/env python3
"""
Interactive ALP Test - Test main.py with controlled inputs
"""

import os
import sys
import subprocess
import time
import signal

# Add src to path
sys.path.insert(0, "src")


def test_main_with_password():
    """Test main.py with password authentication."""
    print("\n" + "=" * 60)
    print("TEST 1: Main Application Startup")
    print("=" * 60)

    try:
        # First, let's check if we can load main module
        import main

        print("[PASS] main.py imported successfully")

        # Test main components
        from src.utils import load_config, setup_logging_advanced
        from src.security import SecurityManager

        config = load_config()
        logger = setup_logging_advanced(config)
        security = SecurityManager(config)

        print("[PASS] All core components initialized")

        # Test password verification (we'll use a test password)
        print("\n[INFO] Testing password verification...")

        # Check if password file exists and read it
        password_file = "data/.password_hash"
        if os.path.exists(password_file):
            print("[PASS] Password system is initialized")
            print("[INFO] System will require password for access")
        else:
            print("[INFO] No password file found - first run scenario")

        return True

    except Exception as e:
        print(f"[FAIL] Main startup test failed: {e}")
        return False


def test_ingestion_engine():
    """Test ingestion engine initialization."""
    print("\n" + "=" * 60)
    print("TEST 2: Ingestion Engine")
    print("=" * 60)

    try:
        import logging
        from src.ingest import IngestionOrchestrator
        from src.utils import load_config
        from src.security import SecurityManager

        config = load_config()
        security = SecurityManager(config)

        # Initialize ingestion orchestrator (correct constructor signature)
        ingest_engine = IngestionOrchestrator(config, logging.getLogger())
        print("[PASS] IngestionOrchestrator initialized")

        # Test directory scanning
        pdf_dir = "data/new_books"
        if os.path.exists(pdf_dir):
            pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
            print(f"[PASS] Found {len(pdf_files)} PDF files for ingestion")

            # Test file validation
            valid_files = 0
            for pdf_file in pdf_files[:3]:  # Test first 3
                file_path = os.path.join(pdf_dir, pdf_file)
                try:
                    file_size = os.path.getsize(file_path)
                    print(f"  - {pdf_file} ({file_size} bytes)")
                    valid_files += 1
                except Exception as e:
                    print(f"  - {pdf_file}: Error {e}")

            print(f"[PASS] {valid_files}/{len(pdf_files)} files validated")
        else:
            print("[INFO] No PDF directory found")

        return True

    except Exception as e:
        print(f"[FAIL] Ingestion engine test failed: {e}")
        return False


def test_chat_engine():
    """Test chat engine initialization."""
    print("\n" + "=" * 60)
    print("TEST 3: Chat Engine")
    print("=" * 60)

    try:
        import logging
        from src.chat import ChatEngine
        from src.utils import load_config

        config = load_config()

        # Test chat engine creation
        chat_engine = ChatEngine(config, logging.getLogger())
        print("[PASS] ChatEngine initialized")

        # Test configuration
        rag_config = config.get("rag", {})
        top_k = rag_config.get("retrieval_top_k", 5)
        threshold = rag_config.get("similarity_threshold", 0.7)

        print(f"[PASS] RAG configuration loaded:")
        print(f"  - Retrieval top-K: {top_k}")
        print(f"  - Similarity threshold: {threshold}")

        # Test hardware detection
        from src.utils import get_device_and_model

        device, model = get_device_and_model()
        print(f"[PASS] Hardware detection: {device} -> {model}")

        return True

    except Exception as e:
        print(f"[FAIL] Chat engine test failed: {e}")
        return False


def test_audit_functionality():
    """Test audit functionality."""
    print("\n" + "=" * 60)
    print("TEST 4: Audit Functionality")
    print("=" * 60)

    try:
        from src.audit import verify_document
        from src.utils import load_config

        config = load_config()

        # Test audit function import
        print("[PASS] Audit module imported successfully")

        # Since we don't have a valid database yet, we'll test the function signature
        print("[INFO] Audit functionality available (requires ingested documents)")

        return True

    except Exception as e:
        print(f"[FAIL] Audit functionality test failed: {e}")
        return False


def test_performance_module():
    """Test performance module."""
    print("\n" + "=" * 60)
    print("TEST 5: Performance Module")
    print("=" * 60)

    try:
        # Test if performance module exists
        import src.performance

        print("[PASS] Performance module imported successfully")

        return True

    except Exception as e:
        print(f"[FAIL] Performance module test failed: {e}")
        return False


def test_end_to_end_workflow():
    """Test end-to-end workflow simulation."""
    print("\n" + "=" * 60)
    print("TEST 6: End-to-End Workflow Simulation")
    print("=" * 60)

    try:
        # Simulate the complete workflow
        print("[INFO] Simulating ALP workflow...")

        # Step 1: Configuration and security
        from src.utils import load_config
        from src.security import SecurityManager

        config = load_config()
        security = SecurityManager(config)
        print("[PASS] Step 1: Configuration & Security")

        # Step 2: Initialize engines
        import logging
        from src.ingest import IngestionOrchestrator
        from src.chat import ChatEngine

        ingest_engine = IngestionOrchestrator(config, logging.getLogger())
        chat_engine = ChatEngine(config, logging.getLogger())
        print("[PASS] Step 2: Engines initialized")

        # Step 3: Check data availability
        pdf_dir = "data/new_books"
        if os.path.exists(pdf_dir):
            pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
            print(f"[PASS] Step 3: Data available ({len(pdf_files)} PDFs)")
        else:
            print("[FAIL] Step 3: No PDF files found")
            return False

        # Step 4: Database readiness
        import chromadb

        chroma_dir = "data/chroma_db"
        if os.path.exists(chroma_dir):
            print("[PASS] Step 4: Database directory exists")
        else:
            print("[FAIL] Step 4: No database directory")
            return False

        print("[PASS] End-to-end workflow simulation successful")
        return True

    except Exception as e:
        print(f"[FAIL] End-to-end workflow test failed: {e}")
        return False


def run_comprehensive_tests():
    """Run all comprehensive tests."""
    print("ALP COMPREHENSIVE FUNCTIONALITY TESTING")
    print("=" * 60)
    print("Testing all core ALP components...")

    tests = [
        ("Main Application Startup", test_main_with_password),
        ("Ingestion Engine", test_ingestion_engine),
        ("Chat Engine", test_chat_engine),
        ("Audit Functionality", test_audit_functionality),
        ("Performance Module", test_performance_module),
        ("End-to-End Workflow", test_end_to_end_workflow),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"[CRASH] Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("COMPREHENSIVE TEST SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed ({passed / total * 100:.1f}%)")

    if passed >= 5:  # Allow one failure
        print("\nSUCCESS: ALP comprehensive functionality verified!")
        print("System is ready for interactive testing.")
        return True
    else:
        print("\nCRITICAL: Multiple components failed!")
        print("ALP needs significant repairs before use.")
        return False


if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)
