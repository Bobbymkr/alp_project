#!/usr/bin/env python3
"""
Phoenix Migration System - Quick Verification Script
Tests that all migration components can be imported and initialized.
"""

import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def test_migration_imports():
    """Test that all migration modules can be imported."""
    print("Testing migration imports...")

    try:
        from src.migration import MigrationManager, MigrationState

        print("  [OK] Migration imports successful")
        return True
    except Exception as e:
        print(f"  [FAIL] Migration import failed: {e}")
        return False


def test_migration_state():
    """Test migration state management."""
    print("Testing migration state...")

    try:
        from src.migration.migration_state import (
            MigrationState,
            MigrationStateManager,
            MigrationStatus,
        )

        # Test state creation
        state = MigrationState()
        assert state.embedding_model_name == ""
        assert state.migration_version == "1.0.0"
        print("  [OK] MigrationState creation successful")

        # Test state serialization
        state_dict = state.to_dict()
        assert "migration_version" in state_dict
        print("  [OK] State serialization successful")

        # Test state manager (in memory, no file)
        manager = MigrationStateManager("/tmp/test_migration_state.json")
        loaded = manager.load_state()
        assert loaded.migration_version == "1.0.0"
        print("  [OK] StateManager works")

        return True
    except Exception as e:
        print(f"  [FAIL] Migration state test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_migration_manager_init():
    """Test migration manager initialization."""
    print("Testing migration manager initialization...")

    try:
        from src.migration import MigrationManager
        from src.utils import load_config

        # Load config
        config = load_config()

        # Initialize manager
        manager = MigrationManager(config)

        assert manager.config is not None
        assert "migration" in manager.config
        print("  [OK] MigrationManager initialization successful")
        print(f"  [OK] Backup retention: {manager.backup_retention_hours} hours")
        print(f"  [OK] Batch size: {manager.batch_size}")

        return True
    except Exception as e:
        print(f"  [FAIL] Migration manager test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_api_routes():
    """Test API routes import."""
    print("Testing API routes...")

    try:
        from api.migration_routes import router, MigrationStatusResponse

        print("  [OK] Migration API routes import successful")

        # Test that we can create response models
        response = MigrationStatusResponse(
            migration_needed=False,
            read_only_mode=False,
            current_model="test-model",
            stored_model="test-model",
            last_migration=None,
            last_status="never_run",
            is_migrating=False,
            message="Test successful",
        )
        print("  [OK] Response model creation successful")

        return True
    except Exception as e:
        print(f"  [FAIL] API routes test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_config_loading():
    """Test that config loads with migration settings."""
    print("Testing configuration...")

    try:
        from src.utils import load_config

        config = load_config()

        assert "migration" in config, "Migration section not found in config"
        migration_config = config["migration"]

        assert migration_config.get("enabled") == True
        assert migration_config.get("auto_migrate") == False
        assert migration_config.get("backup_retention_hours") == 168

        print("  [OK] Migration configuration present and correct")
        print(f"  [OK] Auto-migrate: {migration_config.get('auto_migrate')}")
        print(
            f"  [OK] Backup retention: {migration_config.get('backup_retention_hours')} hours"
        )

        return True
    except Exception as e:
        print(f"  [FAIL] Config test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """Run all verification tests."""
    print("\n" + "=" * 60)
    print("PHOENIX MIGRATION SYSTEM - VERIFICATION")
    print("=" * 60 + "\n")

    tests = [
        ("Migration Imports", test_migration_imports),
        ("Migration State", test_migration_state),
        ("Migration Manager", test_migration_manager_init),
        ("API Routes", test_api_routes),
        ("Configuration", test_config_loading),
    ]

    results = []
    for name, test_func in tests:
        print(f"\n{name}:")
        print("-" * 40)
        result = test_func()
        results.append((name, result))

    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "[OK] PASS" if result else "[FAIL] FAIL"
        print(f"{status:10} {name}")

    print(f"\n{passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] ALL TESTS PASSED - Phoenix Migration System is ready!")
        return 0
    else:
        print(f"\n[WARNING] {total - passed} test(s) failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
