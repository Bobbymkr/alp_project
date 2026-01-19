#!/usr/bin/env python3
"""
Test ALP Authentication and Basic Functionality
"""

import os
import sys
import subprocess
import time
import signal

# Add src to path
sys.path.insert(0, "src")


def test_imports():
    """Test if all required modules can be imported."""
    print("\n" + "=" * 60)
    print("TEST 1: Module Import Verification")
    print("=" * 60)

    try:
        from src.utils import load_config, setup_logging_advanced

        print("[PASS] src.utils imported successfully")
    except Exception as e:
        print(f"[FAIL] src.utils import failed: {e}")
        return False

    try:
        from src.security import SecurityManager

        print("[PASS] src.security imported successfully")
    except Exception as e:
        print(f"[FAIL] src.security import failed: {e}")
        return False

    try:
        from src.ingest import IngestionEngine

        print("[PASS] src.ingest imported successfully")
    except Exception as e:
        print(f"[FAIL] src.ingest import failed: {e}")
        return False

    try:
        from src.chat import ChatEngine

        print("[PASS] src.chat imported successfully")
    except Exception as e:
        print(f"[FAIL] src.chat import failed: {e}")
        return False

    try:
        from src.audit import verify_document

        print("[PASS] src.audit imported successfully")
    except Exception as e:
        print(f"[FAIL] src.audit import failed: {e}")
        return False

    return True


def test_config_loading():
    """Test configuration loading."""
    print("\n" + "=" * 60)
    print("TEST 2: Configuration Loading")
    print("=" * 60)

    try:
        from src.utils import load_config

        config = load_config()
        print("[PASS] Configuration loaded successfully")

        # Check key sections
        required_sections = [
            "system",
            "security",
            "model",
            "text_processing",
            "chromadb",
        ]
        for section in required_sections:
            if section in config:
                print(f"✓ Section '{section}' present")
            else:
                print(f"✗ Section '{section}' missing")
                return False

        return True
    except Exception as e:
        print(f"[FAIL] Configuration loading failed: {e}")
        return False


def test_security_manager():
    """Test security manager initialization."""
    print("\n" + "=" * 60)
    print("TEST 3: Security Manager")
    print("=" * 60)

    try:
        from src.utils import load_config
        from src.security import SecurityManager

        config = load_config()
        security = SecurityManager(config)
        print("✓ SecurityManager initialized")

        # Test password hash existence
        if os.path.exists("data/.password_hash"):
            print("✓ Password hash file exists")
        else:
            print("✗ Password hash file missing")

        return True
    except Exception as e:
        print(f"✗ Security Manager test failed: {e}")
        return False


def test_database_connection():
    """Test ChromaDB connection."""
    print("\n" + "=" * 60)
    print("TEST 4: Database Connection")
    print("=" * 60)

    try:
        import chromadb
        from src.utils import load_config

        config = load_config()
        chroma_config = config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_directory = chroma_config.get("persist_directory", "data/chroma_db")

        # Check if database exists
        if os.path.exists(persist_directory):
            print(f"✓ ChromaDB directory exists: {persist_directory}")
        else:
            print(f"✗ ChromaDB directory missing: {persist_directory}")
            return False

        # Test connection
        client = chromadb.PersistentClient(
            path=persist_directory,
            settings=chromadb.config.Settings(
                anonymized_telemetry=False, allow_reset=True
            ),
        )

        collection = client.get_collection(name=collection_name)
        print("✓ ChromaDB connection successful")

        # Get collection stats
        try:
            count = collection.count()
            print(f"✓ Collection '{collection_name}' has {count} documents")
        except Exception as e:
            print(f"⚠ Could not get document count: {e}")

        return True
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return False


def test_hardware_detection():
    """Test hardware detection (CPU/GPU)."""
    print("\n" + "=" * 60)
    print("TEST 5: Hardware Detection")
    print("=" * 60)

    try:
        from src.utils import get_device_and_model

        device, model = get_device_and_model()
        print(f"✓ Hardware detection successful")
        print(f"  Device: {device}")
        print(f"  Model: {model}")

        if device == "cuda":
            try:
                import torch

                if torch.cuda.is_available():
                    print(f"✓ CUDA available: {torch.cuda.get_device_name(0)}")
                else:
                    print("⚠ CUDA not available despite detection")
            except ImportError:
                print("⚠ PyTorch not available for CUDA verification")

        return True
    except Exception as e:
        print(f"✗ Hardware detection failed: {e}")
        return False


def test_pdf_processing():
    """Test PDF processing with available files."""
    print("\n" + "=" * 60)
    print("TEST 6: PDF Processing")
    print("=" * 60)

    try:
        from src.utils import validate_pdf_file
        import os

        pdf_dir = "data/new_books"
        if not os.path.exists(pdf_dir):
            print(f"✗ Directory {pdf_dir} not found")
            return False

        pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
        if not pdf_files:
            print(f"✗ No PDF files found in {pdf_dir}")
            return False

        print(f"✓ Found {len(pdf_files)} PDF files")

        for pdf_file in pdf_files[:3]:  # Test first 3 files
            pdf_path = os.path.join(pdf_dir, pdf_file)
            try:
                if validate_pdf_file(pdf_path):
                    print(f"✓ Valid PDF: {pdf_file}")
                else:
                    print(f"✗ Invalid PDF: {pdf_file}")
            except Exception as e:
                print(f"⚠ Error validating {pdf_file}: {e}")

        return True
    except Exception as e:
        print(f"✗ PDF processing test failed: {e}")
        return False


def run_all_tests():
    """Run all basic functionality tests."""
    print("ALP BASIC FUNCTIONALITY TESTING")
    print("=" * 60)

    tests = [
        ("Module Imports", test_imports),
        ("Configuration Loading", test_config_loading),
        ("Security Manager", test_security_manager),
        ("Database Connection", test_database_connection),
        ("Hardware Detection", test_hardware_detection),
        ("PDF Processing", test_pdf_processing),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed ({passed / total * 100:.1f}%)")

    if passed == total:
        print("🎉 All tests passed! ALP basic functionality verified.")
        return True
    else:
        print("⚠ Some tests failed. Check logs for details.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
