"""
Quick Vision Factory Test
Version: 1.0
Description: Demonstrates the vision factory in action
"""

import logging
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add project root to path
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from src.ingestion.vision import VisionFactory, VisionLoaderType


def main():
    """Main test function"""
    logger.info("ALP Vision System Test")
    logger.info("=" * 50)

    # Test 1: Create factory and check available loaders
    logger.info("\nTest 1: Checking available loaders")
    factory = VisionFactory()

    available = factory.get_available_loaders()
    logger.info(f"Available loaders: {[loader.value for loader in available]}")

    for loader_type in available:
        loader = factory.create_loader(loader_type)
        logger.info(
            f"  {loader_type.value}: {loader.get_name()} - available={loader.is_available()}"
        )

    # Test 2: Auto loader selection
    logger.info("\nTest 2: Auto loader selection")
    try:
        auto_loader = factory.create_auto_loader()
        logger.info(f"Selected: {auto_loader.get_name()}")
    except Exception as e:
        logger.error(f"Error: {e}")

    # Test 3: Check if we can force CPU
    logger.info("\nTest 3: Creating DeepSeek loader")
    deepseek_loader = factory.create_loader(VisionLoaderType.DEEPSEEK)
    logger.info(f"DeepSeek loader created: {deepseek_loader.get_name()}")
    logger.info(f"DeepSeek available: {deepseek_loader.is_available()}")

    logger.info("\n" + "=" * 50)
    logger.info("Test completed successfully")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback

        logger.error(traceback.format_exc())
        sys.exit(1)
