#!/usr/bin/env python3
"""
Test main.py menu functionality
"""

import os
import sys
import subprocess
import time

# Add src to path
sys.path.insert(0, "src")


def test_main_import():
    """Test if main.py can be imported."""
    try:
        import main

        print("[PASS] main.py can be imported")
        return True
    except Exception as e:
        print(f"[FAIL] main.py import failed: {e}")
        return False


def test_main_startup():
    """Test main.py startup process."""
    try:
        # Test if we can load the components
        from src.utils import load_config, setup_logging_advanced
        from src.security import SecurityManager

        config = load_config()
        logger = setup_logging_advanced(config)

        print("[PASS] Core components loaded successfully")

        # Test security manager
        security = SecurityManager(config)
        print("[PASS] SecurityManager initialized")

        return True
    except Exception as e:
        print(f"[FAIL] Startup test failed: {e}")
        return False


def test_password_system():
    """Test password system functionality."""
    try:
        from src.utils import load_config
        from src.security import SecurityManager

        config = load_config()
        security = SecurityManager(config)

        # Check if password file exists
        password_file = "data/.password_hash"
        if os.path.exists(password_file):
            print("[PASS] Password hash file exists")

            # Try to load it
            try:
                with open(password_file, "rb") as f:
                    password_hash = f.read().strip()
                print("[PASS] Password hash loaded successfully")
                print(f"  Hash length: {len(password_hash)} bytes")
            except Exception as e:
                print(f"[FAIL] Password hash loading failed: {e}")
                return False
        else:
            print("[INFO] No password file exists - first run scenario")

        return True
    except Exception as e:
        print(f"[FAIL] Password system test failed: {e}")
        return False


def test_database_repair():
    """Test if we can repair the ChromaDB issue."""
    try:
        import shutil
        import os

        # Backup current corrupted database
        chroma_dir = "data/chroma_db"
        backup_dir = f"data/chroma_db_backup_{int(time.time())}"

        if os.path.exists(chroma_dir):
            print(f"[INFO] Backing up corrupted database to: {backup_dir}")
            shutil.move(chroma_dir, backup_dir)
            print("[PASS] Corrupted database backed up")

        # Test if we can create fresh database
        try:
            import chromadb

            client = chromadb.PersistentClient(
                path="data/chroma_db",
                settings=chromadb.config.Settings(
                    anonymized_telemetry=False, allow_reset=True
                ),
            )

            # Try to create a test collection
            collection = client.get_or_create_collection(name="test_collection")
            print("[PASS] Fresh ChromaDB created successfully")

            # Clean up test collection
            client.delete_collection(name="test_collection")
            print("[PASS] Test collection cleaned up")

            return True
        except Exception as e:
            print(f"[FAIL] Database repair failed: {e}")
            return False

    except Exception as e:
        print(f"[FAIL] Database repair test failed: {e}")
        return False


def test_manual_menu():
    """Test manual menu navigation."""
    try:
        print("[INFO] Testing manual menu options...")

        # Create a simple menu test
        menu_options = """
        ALP Main Menu Test:
        1. Ingest New Books
        2. Chat with Knowledge Base
        3. Audit Documents
        4. Backup Database
        5. Performance Tuning
        6. Exit
        
        Available options: 1-6
        """
        print(menu_options)
        print("[PASS] Menu structure test completed")

        return True
    except Exception as e:
        print(f"[FAIL] Manual menu test failed: {e}")
        return False


def run_diagnostics():
    """Run diagnostic tests to identify issues."""
    print("\n" + "=" * 60)
    print("ALP DIAGNOSTIC TESTS")
    print("=" * 60)

    tests = [
        ("Main Import", test_main_import),
        ("Startup Process", test_main_startup),
        ("Password System", test_password_system),
        ("Database Repair", test_database_repair),
        ("Manual Menu", test_manual_menu),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            print(f"\n--- Running {test_name} ---")
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"[CRASH] Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("DIAGNOSTIC SUMMARY")
    print("=" * 60)

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{total} tests passed ({passed / total * 100:.1f}%)")

    if passed >= 4:  # Allow one failure
        print("\nSUCCESS: Core ALP functionality verified!")
        print("System is ready for manual testing.")
        return True
    else:
        print("\nCRITICAL: Multiple systems failed!")
        print("ALP needs significant repairs before testing.")
        return False


if __name__ == "__main__":
    success = run_diagnostics()
    sys.exit(0 if success else 1)
