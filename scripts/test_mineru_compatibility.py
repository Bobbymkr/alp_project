"""
MinerU Compatibility Test
Version: 1.0
Description: Tests if MinerU dependencies are available and integration works

This script runs a quick import check and integration test for MinerU
in the ALP vision system.
"""

import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add project root to path
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def test_mineru_import():
    """Test if MinerU can be imported."""
    logger.info("Testing MinerU import...")
    try:
        from src.ingestion.vision import MinerUVisionLoader, MINERU_AVAILABLE

        logger.info(f"MinerU available: {MINERU_AVAILABLE}")
        return MINERU_AVAILABLE
    except ImportError as e:
        logger.error(f"Failed to import MinerU: {e}")
        return False


def test_vision_factory_with_mineru():
    """Test if vision factory supports MinerU."""
    logger.info("\nTesting Vision Factory with MinerU...")
    try:
        from src.ingestion.vision import VisionFactory, VisionLoaderType

        factory = VisionFactory()
        logger.info("VisionFactory created successfully")

        # Check available loaders
        available_loaders = factory.get_available_loaders()
        logger.info(
            f"Available loaders: {[loader.value for loader in available_loaders]}"
        )

        # Check if MINERU is available as a type
        if VisionLoaderType.MINERU in available_loaders:
            logger.info("MinerU loader available")
            return True
        else:
            logger.warning(
                "MinerU loader not available (not installed or not configured)"
            )
            return False

    except Exception as e:
        logger.error(f"Vision factory test failed: {e}")
        import traceback

        logger.error(traceback.format_exc())
        return False


def main():
    """Main test function."""
    logger.info("ALP MinerU Integration Test")
    logger.info("=" * 50)

    # Run tests
    tests = [
        ("MinerU Import", test_mineru_import),
        ("Vision Factory Integration", test_vision_factory_with_mineru),
    ]

    passed = 0
    for test_name, test_func in tests:
        logger.info(f"\n{'=' * 20} {test_name} {'=' * 20}")
        try:
            result = test_func()
            if result:
                logger.info("✓ PASS")
                passed += 1
            else:
                logger.warning("✗ FAIL")
        except Exception as e:
            logger.error(f"✗ FAIL: {e}")

    logger.info("\n" + "=" * 50)
    logger.info(f"Results: {passed}/{len(tests)} tests passed")

    if passed == len(tests):
        logger.info("\n✅ MinerU integration successful")
    else:
        logger.warning("\n⚠️  MinerU integration has issues - please check dependencies")


if __name__ == "__main__":
    main()
