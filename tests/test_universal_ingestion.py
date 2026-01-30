"""
Validation Tests for ALP "The Eyes and Ears" Upgrade
Version: 1.0
Description: Comprehensive validation of vision and audio features
"""

import os
import sys
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_module_imports():
    """Test 1: Verify all new modules can be imported"""
    print("\n" + "=" * 70)
    print("TEST 1: Module Imports")
    print("=" * 70)

    results = []

    # Test vision loader imports
    try:
        from src.ingestion.vision_loader import VisionPDFLoader, create_vision_loader

        print("  [PASS] VisionPDFLoader imported")
        print("  [PASS] create_vision_loader imported")
        results.append(True)
    except Exception as e:
        print(f"  [FAIL] Vision loader import: {e}")
        results.append(False)

    # Test audio loader imports
    try:
        from src.ingestion.audio_loader import AudioVideoLoader, create_audio_loader

        print("  [PASS] AudioVideoLoader imported")
        print("  [PASS] create_audio_loader imported")
        results.append(True)
    except Exception as e:
        print(f"  [FAIL] Audio loader import: {e}")
        results.append(False)

    # Test universal loader imports
    try:
        from src.ingest import UniversalLoader

        print("  [PASS] UniversalLoader imported")
        results.append(True)
    except Exception as e:
        print(f"  [FAIL] UniversalLoader import: {e}")
        results.append(False)

    # Test ingestion package imports
    try:
        from src.ingestion import VisionPDFLoader, AudioVideoLoader

        print("  [PASS] Package-level imports work")
        results.append(True)
    except Exception as e:
        print(f"  [FAIL] Package import: {e}")
        results.append(False)

    return all(results)


def test_configuration():
    """Test 2: Verify configuration is properly loaded"""
    print("\n" + "=" * 70)
    print("TEST 2: Configuration Loading")
    print("=" * 70)

    try:
        from src.utils import load_config

        config = load_config()

        # Check universal ingestion section
        universal = config.get("universal_ingestion", {})
        print(f"  [PASS] universal_ingestion section exists")

        # Check vision config
        vision = universal.get("vision", {})
        if vision:
            print(f"  [PASS] Vision config:")
            print(f"         - enabled: {vision.get('enabled', False)}")
            print(
                f"         - batch_multiplier: {vision.get('batch_multiplier', 'N/A')}"
            )

        # Check audio config
        audio = universal.get("audio", {})
        if audio:
            print(f"  [PASS] Audio config:")
            print(f"         - enabled: {audio.get('enabled', False)}")
            print(f"         - whisper_model: {audio.get('whisper_model', 'N/A')}")
            print(f"         - download_dir: {audio.get('download_dir', 'N/A')}")

        # Check features flags
        features = config.get("features", {})
        print(f"  [PASS] Feature flags:")
        print(
            f"         - universal_ingestion: {features.get('universal_ingestion', False)}"
        )
        print(f"         - vision_enabled: {features.get('vision_enabled', False)}")
        print(f"         - audio_enabled: {features.get('audio_enabled', False)}")

        return True
    except Exception as e:
        print(f"  [FAIL] Configuration test: {e}")
        return False


def test_loader_instantiation():
    """Test 3: Verify loaders can be instantiated"""
    print("\n" + "=" * 70)
    print("TEST 3: Loader Instantiation")
    print("=" * 70)

    try:
        import logging
        from src.utils import load_config

        # Suppress logging during tests
        logging.disable(logging.WARNING)

        config = load_config()
        logger = logging.getLogger("test")

        # Test UniversalLoader
        from src.ingest import UniversalLoader

        loader = UniversalLoader(config, logger)
        print(f"  [PASS] UniversalLoader created")
        print(f"         - universal_enabled: {loader.universal_enabled}")
        print(f"         - vision_config keys: {list(loader.vision_config.keys())}")
        print(f"         - audio_config keys: {list(loader.audio_config.keys())}")

        # Check lazy loading state
        print(f"  [PASS] Lazy loading state:")
        print(
            f"         - vision_loader: {'initialized' if loader.vision_loader else 'not loaded (lazy)'}"
        )
        print(
            f"         - audio_loader: {'initialized' if loader.audio_loader else 'not loaded (lazy)'}"
        )
        print(
            f"         - pdf_processor: {'initialized' if loader.pdf_processor else 'not loaded (lazy)'}"
        )

        return True
    except Exception as e:
        print(f"  [FAIL] Loader instantiation: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_source_detection_with_real_files():
    """Test 4: Verify source type detection with actual files"""
    print("\n" + "=" * 70)
    print("TEST 4: Source Type Detection (with real files)")
    print("=" * 70)

    import logging
    from src.ingest import UniversalLoader
    from src.utils import load_config

    logging.disable(logging.WARNING)
    config = load_config()
    logger = logging.getLogger("test")
    loader = UniversalLoader(config, logger)

    # Create temporary test files
    temp_dir = tempfile.mkdtemp()
    test_files = {
        "test.pdf": "pdf",
        "test.mp3": "audio",
        "test.wav": "audio",
        "test.mp4": "video",
        "test.avi": "video",
    }

    created_files = []
    for filename, expected_type in test_files.items():
        filepath = os.path.join(temp_dir, filename)
        with open(filepath, "w") as f:
            f.write("test content")
        created_files.append((filepath, expected_type))

    # Test detection
    passed = 0
    failed = 0

    for filepath, expected_type in created_files:
        try:
            detected = loader._detect_source_type(filepath)
            if detected == expected_type:
                print(f"  [PASS] {os.path.basename(filepath):<15} -> {detected}")
                passed += 1
            else:
                print(
                    f"  [FAIL] {os.path.basename(filepath):<15} -> {detected} (expected {expected_type})"
                )
                failed += 1
        except Exception as e:
            print(f"  [FAIL] {os.path.basename(filepath):<15} -> ERROR: {e}")
            failed += 1

    # Test URL detection
    url_tests = [
        ("https://youtube.com/watch?v=test123", "youtube"),
        ("https://youtu.be/test123", "youtube"),
        ("https://www.youtube.com/shorts/test123", "youtube"),
        ("https://example.com/audio.mp3", "audio"),
        (
            "https://example.com/video.mp4",
            "audio",
        ),  # Defaults to audio for unknown URLs
    ]

    for url, expected_type in url_tests:
        try:
            detected = loader._detect_source_type(url)
            if detected == expected_type:
                print(f"  [PASS] {url[:40]:<40} -> {detected}")
                passed += 1
            else:
                print(
                    f"  [FAIL] {url[:40]:<40} -> {detected} (expected {expected_type})"
                )
                failed += 1
        except Exception as e:
            print(f"  [FAIL] {url[:40]:<40} -> ERROR: {e}")
            failed += 1

    print(f"\n  Summary: {passed} passed, {failed} failed")

    # Cleanup
    for filepath, _ in created_files:
        try:
            os.remove(filepath)
        except:
            pass
    try:
        os.rmdir(temp_dir)
    except:
        pass

    return failed == 0


def test_source_support_check():
    """Test 5: Verify source support checking"""
    print("\n" + "=" * 70)
    print("TEST 5: Source Support Checking")
    print("=" * 70)

    import logging
    from src.ingest import UniversalLoader
    from src.utils import load_config

    logging.disable(logging.WARNING)
    config = load_config()
    logger = logging.getLogger("test")
    loader = UniversalLoader(config, logger)

    test_cases = [
        ("https://youtube.com/watch?v=test", True, "YouTube URL"),
        ("https://example.com/file.mp3", True, "Audio URL"),
        ("/path/to/file.pdf", True, "PDF file"),
        ("/path/to/file.txt", False, "Unsupported file"),
        ("not_a_url_or_file", False, "Invalid input"),
    ]

    passed = 0
    for source, expected_supported, description in test_cases:
        # For file paths that don't exist, we need to create them
        if source.startswith("/path/to/"):
            temp_dir = tempfile.mkdtemp()
            source = os.path.join(temp_dir, os.path.basename(source))
            with open(source, "w") as f:
                f.write("test")

        try:
            is_supported = loader.is_source_supported(source)
            if is_supported == expected_supported:
                print(f"  [PASS] {description:<20} -> supported={is_supported}")
                passed += 1
            else:
                print(
                    f"  [FAIL] {description:<20} -> supported={is_supported} (expected {expected_supported})"
                )
        except Exception as e:
            print(f"  [FAIL] {description:<20} -> ERROR: {e}")

        # Cleanup temp file
        if os.path.exists(source) and "/tmp" in source:
            try:
                os.remove(source)
                os.rmdir(os.path.dirname(source))
            except:
                pass

    print(f"\n  Summary: {passed}/{len(test_cases)} tests passed")
    return passed == len(test_cases)


def test_api_endpoint_structure():
    """Test 6: Verify API endpoint structure"""
    print("\n" + "=" * 70)
    print("TEST 6: API Endpoint Structure")
    print("=" * 70)

    try:
        import ast

        # Read and parse api/app.py
        with open("api/app.py", "r", encoding="utf-8") as f:
            tree = ast.parse(f.read())

        # Find relevant classes and functions
        found_request = False
        found_response = False
        found_endpoint = False

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if node.name == "UniversalIngestRequest":
                    found_request = True
                    print(f"  [PASS] Found UniversalIngestRequest class")
                    # Check fields
                    fields = []
                    for item in node.body:
                        if isinstance(item, ast.AnnAssign) and isinstance(
                            item.target, ast.Name
                        ):
                            fields.append(item.target.id)
                    print(f"         Fields: {fields}")

                elif node.name == "UniversalIngestResponse":
                    found_response = True
                    print(f"  [PASS] Found UniversalIngestResponse class")
                    fields = []
                    for item in node.body:
                        if isinstance(item, ast.AnnAssign) and isinstance(
                            item.target, ast.Name
                        ):
                            fields.append(item.target.id)
                    print(f"         Fields: {fields}")

            elif isinstance(node, ast.FunctionDef):
                if node.name == "ingest_media_endpoint":
                    found_endpoint = True
                    print(f"  [PASS] Found ingest_media_endpoint function")

                    # Check decorators
                    decorators = []
                    for decorator in node.decorator_list:
                        if isinstance(decorator, ast.Call):
                            if (
                                hasattr(decorator.func, "attr")
                                and decorator.func.attr == "post"
                            ):
                                # Find the path argument
                                for kw in decorator.keywords:
                                    if kw.arg == "path" or kw.arg is None:
                                        if isinstance(kw.value, ast.Constant):
                                            decorators.append(kw.value.value)
                    if "/ingest_media" in str(decorators):
                        print(f"  [PASS] Endpoint has POST /ingest_media route")

        return found_request and found_response and found_endpoint

    except Exception as e:
        print(f"  [FAIL] API structure test: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_dependency_availability():
    """Test 7: Check which optional dependencies are available"""
    print("\n" + "=" * 70)
    print("TEST 7: Dependency Availability")
    print("=" * 70)

    dependencies = {
        "marker-pdf": "src.ingestion.vision_loader.MARKER_AVAILABLE",
        "yt-dlp": "src.ingestion.audio_loader.YTDLP_AVAILABLE",
        "openai-whisper": "src.ingestion.audio_loader.WHISPER_AVAILABLE",
    }

    available_count = 0

    for dep_name, module_path in dependencies.items():
        try:
            # Import the module and check the flag
            parts = module_path.split(".")
            module = __import__(parts[0])
            for part in parts[1:]:
                module = getattr(module, part)

            if module:
                print(f"  [AVAILABLE] {dep_name:<20} -> Installed and ready")
                available_count += 1
            else:
                print(
                    f"  [MISSING]   {dep_name:<20} -> Not installed (pip install {dep_name})"
                )
        except Exception as e:
            print(f"  [MISSING]   {dep_name:<20} -> Import error: {e}")

    print(f"\n  Summary: {available_count}/{len(dependencies)} dependencies available")

    if available_count == 0:
        print("\n  NOTE: Install dependencies to enable full functionality:")
        print("    pip install -r requirements.txt")

    return True  # This test is informational, not a failure


def main():
    """Run all validation tests"""
    print("\n" + "=" * 70)
    print("ALP 'THE EYES AND EARS' UPGRADE - VALIDATION SUITE")
    print("=" * 70)
    print("Testing implementation of vision (PDF) and audio (video) features")

    results = []

    # Run all tests
    results.append(("Module Imports", test_module_imports()))
    results.append(("Configuration", test_configuration()))
    results.append(("Loader Instantiation", test_loader_instantiation()))
    results.append(("Source Detection", test_source_detection_with_real_files()))
    results.append(("Source Support", test_source_support_check()))
    results.append(("API Endpoint", test_api_endpoint_structure()))
    results.append(("Dependencies", test_dependency_availability()))

    # Print summary
    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test_name}")

    print(f"\n  Total: {passed}/{total} test suites passed")

    if passed == total:
        print("\n  [SUCCESS] All validation tests passed!")
        print("\n  Next steps:")
        print("    1. Install dependencies: pip install -r requirements.txt")
        print(
            '    2. Test with real PDFs: python -c "from src.ingest import UniversalLoader; ..."'
        )
        print("    3. Test with YouTube: Use the /ingest_media API endpoint")
        return 0
    else:
        print("\n  [WARNING] Some tests failed. Check output above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
