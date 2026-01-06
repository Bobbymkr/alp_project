"""
Day 2 PDF Processing Tests
Tests for PDFProcessor class implementation.
"""

import sys
import os
import tempfile
from src.utils import load_config, setup_logging
from src.ingest import PDFProcessor

print("=" * 70)
print("DAY 2 PDF PROCESSING TESTS")
print("=" * 70)

# Setup
config = load_config()
logger = setup_logging(config)
processor = PDFProcessor(config, logger)

# Track results
tests_passed = 0
tests_failed = 0
tests_skipped = 0


def test(name: str, condition: bool, skip: bool = False):
    """Run a test and track results."""
    global tests_passed, tests_failed, tests_skipped
    
    if skip:
        print(f"⏭ SKIP: {name}")
        tests_skipped += 1
        return
    
    if condition:
        print(f"✓ PASS: {name}")
        tests_passed += 1
    else:
        print(f"✗ FAIL: {name}")
        tests_failed += 1


# Test 1: PDFProcessor instantiation
print("\n[TEST 1] PDFProcessor Instantiation")
print("-" * 70)
test("PDFProcessor can be instantiated", processor is not None)
test("PDFProcessor has config", processor.config is not None)
test("PDFProcessor has logger", processor.logger is not None)


# Test 2: validate_pdf method
print("\n[TEST 2] PDF Validation")
print("-" * 70)

# Test with non-existent file
test("validate_pdf returns False for non-existent file", 
     not processor.validate_pdf("nonexistent.pdf"))

# Test with existing non-PDF file
test_file = "config.yaml"
if os.path.exists(test_file):
    test("validate_pdf returns False for non-PDF file", 
         not processor.validate_pdf(test_file))

# Test with empty path
test("validate_pdf returns False for empty path", 
     not processor.validate_pdf(""))


# Test 3: get_page_count method
print("\n[TEST 3] Page Count Extraction")
print("-" * 70)

# Test with non-existent file
test("get_page_count returns 0 for non-existent file", 
     processor.get_page_count("nonexistent.pdf") == 0)

# Test with invalid file
test("get_page_count returns 0 for invalid file", 
     processor.get_page_count("config.yaml") == 0)


# Test 4: extract_metadata method
print("\n[TEST 4] Metadata Extraction")
print("-" * 70)

# Test with non-existent file
metadata = processor.extract_metadata("nonexistent.pdf")
test("extract_metadata returns dict for non-existent file", 
     isinstance(metadata, dict))
test("extract_metadata has required keys", 
     all(key in metadata for key in ['title', 'author', 'page_count', 'file_path']))
test("extract_metadata returns 0 pages for invalid file", 
     metadata.get('page_count', -1) == 0)


# Test 5: extract_text method
print("\n[TEST 5] Text Extraction")
print("-" * 70)

# Test with non-existent file
text = processor.extract_text("nonexistent.pdf")
test("extract_text returns None for non-existent file", 
     text is None)

# Test with invalid file
text = processor.extract_text("config.yaml")
test("extract_text returns None for invalid file", 
     text is None)


# Test 6: Error handling (fail-soft)
print("\n[TEST 6] Error Handling (Fail-Soft)")
print("-" * 70)

# Test that methods don't crash on errors
try:
    result = processor.extract_text("nonexistent.pdf")
    test("extract_text doesn't crash on error", True)
except Exception as e:
    test("extract_text doesn't crash on error", False)

try:
    result = processor.extract_metadata("nonexistent.pdf")
    test("extract_metadata doesn't crash on error", True)
except Exception as e:
    test("extract_metadata doesn't crash on error", False)

try:
    result = processor.get_page_count("nonexistent.pdf")
    test("get_page_count doesn't crash on error", True)
except Exception as e:
    test("get_page_count doesn't crash on error", False)


# Test 7: PyMuPDF availability check
print("\n[TEST 7] PyMuPDF Availability")
print("-" * 70)

try:
    import fitz
    test("PyMuPDF (fitz) is available", True)
    pymupdf_available = True
except ImportError:
    test("PyMuPDF (fitz) is available", False)
    pymupdf_available = False
    print("  ⚠ NOTE: PyMuPDF not installed. Some tests will be skipped.")
    print("  Install with: pip install pymupdf")


# Test 8: Integration with utilities
print("\n[TEST 8] Utility Integration")
print("-" * 70)

# Check that validate_pdf uses validate_pdf_file utility
import inspect
source = inspect.getsource(processor.validate_pdf)
test("validate_pdf uses validate_pdf_file utility", 
     'validate_pdf_file' in source)

# Check that extract_text uses sanitize_filename
source = inspect.getsource(processor.extract_text)
test("extract_text uses sanitize_filename utility", 
     'sanitize_filename' in source)

# Check that extract_text uses log_failed_file
test("extract_text uses log_failed_file utility", 
     'log_failed_file' in source)


# Test 9: Type hints
print("\n[TEST 9] Type Hints")
print("-" * 70)

import inspect

# Check extract_text signature
sig = inspect.signature(processor.extract_text)
test("extract_text has type hints", 
     'List' in str(sig.return_annotation) and 'Tuple' in str(sig.return_annotation))

# Check extract_metadata signature
sig = inspect.signature(processor.extract_metadata)
test("extract_metadata has type hints", 
     'Dict' in str(sig.return_annotation))

# Check get_page_count signature
sig = inspect.signature(processor.get_page_count)
test("get_page_count has type hints", 
     'int' in str(sig.return_annotation))


# Test 10: Documentation
print("\n[TEST 10] Documentation")
print("-" * 70)

# Check docstrings
test("PDFProcessor class has docstring", 
     processor.__class__.__doc__ is not None and len(processor.__class__.__doc__) > 50)

test("extract_text has docstring", 
     processor.extract_text.__doc__ is not None)

test("extract_metadata has docstring", 
     processor.extract_metadata.__doc__ is not None)

test("get_page_count has docstring", 
     processor.get_page_count.__doc__ is not None)


# Summary
print("\n" + "=" * 70)
print("TEST SUMMARY")
print("=" * 70)
print(f"✓ Passed: {tests_passed}")
print(f"✗ Failed: {tests_failed}")
print(f"⏭ Skipped: {tests_skipped}")
print(f"Total: {tests_passed + tests_failed + tests_skipped}")

if tests_failed == 0:
    print("\n✅ ALL TESTS PASSED!")
    print("✓ PDFProcessor implementation is correct")
    print("✓ Error handling works (fail-soft)")
    print("✓ Utility integration verified")
    print("✓ Ready for Day 3")
    sys.exit(0)
else:
    print(f"\n❌ {tests_failed} TEST(S) FAILED")
    print("Please review and fix the failing tests.")
    sys.exit(1)

