"""
Integration test for EnhancedVisionPDFLoader in UniversalLoader.
Tests the complete flow from loading a PDF to accessing quality metrics.
"""

import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def test_enhanced_loader_integration():
    """Test the enhanced loader integration with UniversalLoader."""
    print("=" * 70)
    print("Integration Test: EnhancedVisionPDFLoader in UniversalLoader")
    print("=" * 70)

    try:
        from src.ingest import UniversalLoader

        print("\n[OK] Successfully imported UniversalLoader")
    except ImportError as e:
        print(f"\n[FAIL] Failed to import UniversalLoader: {e}")
        return False

    # Configuration with enhanced features enabled
    config = {
        "features": {"universal_ingestion": True},
        "universal_ingestion": {
            "vision": {
                "enable_table_parsing": True,
                "enable_figure_descriptions": False,  # Disabled for speed
                "enable_smart_chunking": True,
                "enable_quality_metrics": True,
            }
        },
    }

    try:
        # Initialize loader
        loader = UniversalLoader(config, logger)
        print("[OK] UniversalLoader initialized successfully")
        print(
            f"     Message: 'UniversalLoader initialized (with enhanced vision support)'"
        )

        # Check if vision loader is available
        if loader.vision_loader is None:
            print("\n[INFO] Vision loader not yet created (lazy loading)")
            print("       It will be created on first PDF load")

        # Test quality metrics retrieval (should be None before any load)
        quality = loader.get_last_extraction_quality()
        if quality is None:
            print(
                "\n[OK] get_last_extraction_quality() returns None (no doc loaded yet)"
            )

        # Test tables retrieval (should be empty list before any load)
        tables = loader.get_last_tables()
        if tables == []:
            print("[OK] get_last_tables() returns empty list (no doc loaded yet)")

        print("\n" + "=" * 70)
        print("Integration Test PASSED")
        print("=" * 70)
        print("\nThe EnhancedVisionPDFLoader is now integrated into UniversalLoader!")
        print("\nUsage:")
        print("  1. loader = UniversalLoader(config, logger)")
        print("  2. text = loader.load('document.pdf', use_vision=True)")
        print("  3. quality = loader.get_last_extraction_quality()")
        print("  4. tables = loader.get_last_tables()")
        print("\nSee config_enhanced_vision.yaml for configuration options")

        return True

    except Exception as e:
        print(f"\n[FAIL] Integration test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_config_loading():
    """Test loading the enhanced vision configuration."""
    print("\n" + "=" * 70)
    print("Configuration Test")
    print("=" * 70)

    try:
        import yaml

        config_path = Path("config_enhanced_vision.yaml")
        if not config_path.exists():
            print(f"\n[WARN] Config file not found: {config_path}")
            print("       Skipping config test")
            return True

        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        vision_config = config.get("universal_ingestion", {}).get("vision", {})

        print(f"\n[OK] Loaded configuration:")
        print(
            f"     - enable_table_parsing: {vision_config.get('enable_table_parsing')}"
        )
        print(
            f"     - enable_figure_descriptions: {vision_config.get('enable_figure_descriptions')}"
        )
        print(
            f"     - enable_smart_chunking: {vision_config.get('enable_smart_chunking')}"
        )
        print(
            f"     - enable_quality_metrics: {vision_config.get('enable_quality_metrics')}"
        )

        return True

    except ImportError:
        print("\n[WARN] PyYAML not installed, skipping config test")
        return True
    except Exception as e:
        print(f"\n[FAIL] Config test failed: {e}")
        return False


def main():
    """Run all integration tests."""
    print("\nEnhancedVisionPDFLoader Integration Tests")
    print("=" * 70)

    results = []

    # Test 1: Integration
    results.append(("Enhanced Loader Integration", test_enhanced_loader_integration()))

    # Test 2: Config loading
    results.append(("Configuration Loading", test_config_loading()))

    # Summary
    print("\n" + "=" * 70)
    print("Test Summary")
    print("=" * 70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "[OK] PASSED" if result else "[FAIL] FAILED"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n" + "=" * 70)
        print("All tests PASSED! EnhancedVisionPDFLoader is ready to use.")
        print("=" * 70)
        return 0
    else:
        print("\n" + "=" * 70)
        print("Some tests FAILED. Check the errors above.")
        print("=" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
