#!/usr/bin/env python3
"""
Simple ALP Test without Unicode characters
"""

import os
import sys

# Add src to path
sys.path.insert(0, "src")


def test_imports():
    """Test if all required modules can be imported."""
    print("\n" + "=" * 60)
    print("TEST 1: Module Import Verification")
    print("=" * 60)

    modules = [
        ("src.utils", "load_config, setup_logging_advanced"),
        ("src.security", "SecurityManager"),
        ("src.ingest", "IngestionEngine"),
        ("src.chat", "ChatEngine"),
        ("src.audit", "verify_document"),
    ]

    failed = []
    for module_name, _components in modules:
        try:
            __import__(module_name)
            print(f"[PASS] {module_name} imported successfully")
        except Exception as e:
            print(f"[FAIL] {module_name} import failed: {e}")
            failed.append(module_name)

    return len(failed) == 0


def test_basic_functionality():
    """Test basic ALP functionality."""
    print("\n" + "=" * 60)
    print("TEST 2: Basic Functionality")
    print("=" * 60)

    # Test config loading
    try:
        from src.utils import load_config

        config = load_config()
        print("[PASS] Configuration loaded successfully")
        print(f"  Project: {config.get('system', {}).get('project_name', 'Unknown')}")
        print(f"  Version: {config.get('system', {}).get('version', 'Unknown')}")
    except Exception as e:
        print(f"[FAIL] Configuration loading failed: {e}")
        return False

    # Test database connection
    try:
        import chromadb

        chroma_config = config.get("chromadb", {})
        persist_directory = chroma_config.get("persist_directory", "data/chroma_db")

        if os.path.exists(persist_directory):
            print(f"[PASS] ChromaDB directory exists: {persist_directory}")

            client = chromadb.PersistentClient(
                path=persist_directory,
                settings=chromadb.config.Settings(
                    anonymized_telemetry=False, allow_reset=True
                ),
            )

            collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
            collection = client.get_collection(name=collection_name)
            count = collection.count()
            print(f"[PASS] Collection '{collection_name}' has {count} documents")
        else:
            print(f"[FAIL] ChromaDB directory missing: {persist_directory}")

    except Exception as e:
        print(f"[FAIL] Database connection failed: {e}")
        return False

    # Test hardware detection
    try:
        from src.utils import get_device_and_model

        device, model = get_device_and_model()
        print(f"[PASS] Hardware detection - Device: {device}, Model: {model}")
    except Exception as e:
        print(f"[FAIL] Hardware detection failed: {e}")
        return False

    return True


def test_file_structure():
    """Test required file structure."""
    print("\n" + "=" * 60)
    print("TEST 3: File Structure")
    print("=" * 60)

    required_dirs = [
        "data",
        "data/chroma_db",
        "data/new_books",
        "data/backups",
        "logs",
        "src",
    ]

    required_files = ["config.yaml", "main.py", "requirements.txt"]

    missing_dirs = []
    missing_files = []

    for directory in required_dirs:
        if os.path.exists(directory):
            print(f"[PASS] Directory exists: {directory}")
        else:
            print(f"[FAIL] Directory missing: {directory}")
            missing_dirs.append(directory)

    for file in required_files:
        if os.path.exists(file):
            print(f"[PASS] File exists: {file}")
        else:
            print(f"[FAIL] File missing: {file}")
            missing_files.append(file)

    # Check for PDF files
    pdf_dir = "data/new_books"
    if os.path.exists(pdf_dir):
        pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
        print(f"[PASS] Found {len(pdf_files)} PDF files in {pdf_dir}")
        for pdf in pdf_files[:3]:
            print(f"  - {pdf}")
    else:
        print("[FAIL] PDF directory not found")

    return len(missing_dirs) == 0 and len(missing_files) == 0


def main():
    """Run all tests."""
    print("ALP FUNCTIONALITY VERIFICATION TESTS")
    print("=" * 60)

    tests = [
        ("Module Imports", test_imports),
        ("Basic Functionality", test_basic_functionality),
        ("File Structure", test_file_structure),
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
    print("TEST SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed ({passed / total * 100:.1f}%)")

    if passed == total:
        print("\nSUCCESS: All basic functionality tests passed!")
        print("ALP is ready for comprehensive testing.")
        return True
    else:
        print("\nWARNING: Some tests failed.")
        print("ALP may have configuration or environment issues.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
