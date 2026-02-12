"""
DeepSeek-OCR-2 Compatibility Test
Version: 1.0
Description: Tests if DeepSeek-OCR-2 dependencies are available

This script runs a quick import check to verify Python 3.13 compatibility
before attempting full integration.
"""

import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def test_deepseek_compatibility():
    """
    Test DeepSeek-OCR-2 imports and basic functionality.
    """
    logger.info(f"Testing DeepSeek-OCR-2 compatibility on Python {sys.version}")
    logger.info("=" * 50)

    # Test required modules
    modules_to_test = [
        ("transformers", "transformers library"),
        ("transformers.AutoModel", "AutoModel class"),
        ("transformers.AutoProcessor", "AutoProcessor class"),
        ("torch", "PyTorch"),
        ("torch.cuda", "CUDA support"),
        ("PIL", "Pillow"),
        ("einops", "einops"),
        ("fitz", "PyMuPDF"),
        ("psutil", "psutil"),
    ]

    failed_modules = []
    succeeded_modules = []

    for module_path, description in modules_to_test:
        logger.debug(f"Testing {module_path}")
        try:
            if "." in module_path:
                # Import submodules
                parts = module_path.split(".")
                module = __import__(parts[0])
                for part in parts[1:]:
                    module = getattr(module, part)
            else:
                __import__(module_path)

            succeeded_modules.append((module_path, description))
            logger.debug(f"✓ {description} available")
        except ImportError as e:
            failed_modules.append((module_path, description, str(e)))
            logger.debug(f"✗ {description} not available: {e}")
        except Exception as e:
            failed_modules.append((module_path, description, str(e)))
            logger.debug(f"✗ {description} failed: {e}")

    logger.info("=" * 50)
    logger.info("Results:")
    logger.info("=" * 50)

    # Report successes
    logger.info(f"\n✅ Successfully imported ({len(succeeded_modules)}):")
    for module_path, description in succeeded_modules:
        logger.info(f"   - {description} ({module_path})")

    # Report failures
    if failed_modules:
        logger.warning(f"\n❌ Failed to import ({len(failed_modules)}):")
        for module_path, description, error in failed_modules:
            logger.warning(f"   - {description} ({module_path}): {error}")

    logger.info("=" * 50)

    # Check PyTorch CUDA support
    logger.info("\nGPU Check:")
    try:
        import torch

        if torch.cuda.is_available():
            logger.info(f"✅ CUDA available: {torch.cuda.get_device_name(0)}")
            logger.info(
                f"   VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB"
            )
        else:
            logger.warning("⚠️ CUDA not available")
    except Exception as e:
        logger.error(f"GPU check failed: {e}")

    # Check system memory
    logger.info("\nSystem Memory:")
    try:
        import psutil

        ram_gb = psutil.virtual_memory().available / 1e9
        logger.info(f"✅ Available RAM: {ram_gb:.1f} GB")
        if ram_gb < 8:
            logger.warning("⚠️  Less than 8GB RAM available - may cause OOM")
    except Exception as e:
        logger.error(f"Memory check failed: {e}")

    logger.info("=" * 50)

    # Determine compatibility level
    critical_modules = {"transformers", "torch", "PIL", "fitz", "psutil"}
    critical_failures = [
        mod for mod, _, _ in failed_modules if mod.split(".")[0] in critical_modules
    ]

    if not critical_failures:
        logger.info("\n✅ DeepSeek-OCR-2 is compatible")
        return True
    else:
        logger.warning("\n⚠️  DeepSeek-OCR-2 has compatibility issues")
        return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test DeepSeek-OCR-2 compatibility")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show debug output"
    )
    args = parser.parse_args()

    if args.verbose:
        logger.setLevel(logging.DEBUG)

    success = test_deepseek_compatibility()

    if success:
        logger.info("\nDeepSeek-OCR-2 integration can proceed")
    else:
        logger.warning("\nPlease resolve the compatibility issues before integrating")
        sys.exit(1)
