"""
Day 3 Text Chunking Tests
Tests for TextChunker class implementation.
"""

import inspect
import sys

from src.ingest import TextChunker
from src.utils import load_config, setup_logging

print("=" * 70)
print("DAY 3 TEXT CHUNKING TESTS")
print("=" * 70)

# Setup
config = load_config()
logger = setup_logging(config)
chunker = TextChunker(config, logger)

# Track results
tests_passed = 0
tests_failed = 0
tests_skipped = 0

# Check LangChain availability
try:
    # Try LangChain 1.x import path first
    try:
        from langchain_core.documents import Document  # noqa: F401
    except ImportError:
        from langchain.schema import Document  # noqa: F401
    
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter  # noqa: F401
    except ImportError:
        from langchain.text_splitter import RecursiveCharacterTextSplitter  # noqa: F401

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    print("[WARNING] LangChain not available. Some tests will be skipped.")
    print("  Install with: pip install langchain")


def check_result(name: str, condition: bool, skip: bool = False):
    """Run a test and track results."""
    global tests_passed, tests_failed, tests_skipped

    if skip:
        print(f"[SKIP] {name}")
        tests_skipped += 1
        return

    if condition:
        print(f"[PASS] {name}")
        tests_passed += 1
    else:
        print(f"[FAIL] {name}")
        tests_failed += 1


# Test 1: TextChunker instantiation
print("\n[TEST 1] TextChunker Instantiation")
print("-" * 70)
check_result("TextChunker can be instantiated", chunker is not None)
check_result("TextChunker has config", chunker.config is not None)
check_result("TextChunker has logger", chunker.logger is not None)
check_result("TextChunker has chunk_size", hasattr(chunker, "chunk_size"))
check_result("TextChunker has chunk_overlap", hasattr(chunker, "chunk_overlap"))
check_result("Chunk size is 500 characters", chunker.chunk_size == 500)
check_result("Chunk overlap is 50 characters", chunker.chunk_overlap == 50)


# Test 2: Configuration loading
print("\n[TEST 2] Configuration Loading")
print("-" * 70)
check_result(
    "Chunk size loaded from config",
    chunker.chunk_size == config.get("text_processing", {}).get("chunk_size", 500),
)
check_result(
    "Chunk overlap loaded from config",
    chunker.chunk_overlap == config.get("text_processing", {}).get("chunk_overlap", 50),
)
check_result("Min chunk size loaded", chunker.min_chunk_size == 100)
check_result("Max chunk size loaded", chunker.max_chunk_size == 1000)
check_result("Separators loaded", len(chunker.separators) > 0)


# Test 3: Text splitting (if LangChain available)
print("\n[TEST 3] Text Chunking")
print("-" * 70)

if LANGCHAIN_AVAILABLE:
    # Test with short text
    short_text = (
        "This is a short text. It has multiple sentences. Each sentence is separate."
    )
    metadata = {"source_file": "test.pdf", "file_hash": "abc123"}

    chunks = chunker.chunk_text(short_text, metadata)
    check_result(
        "chunk_text returns list",
        isinstance(chunks, list),
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result("chunk_text creates chunks", len(chunks) > 0, skip=not LANGCHAIN_AVAILABLE)

    if chunks:
        check_result(
            "Chunks are Document objects",
            hasattr(chunks[0], "page_content"),
            skip=not LANGCHAIN_AVAILABLE,
        )
        check_result(
            "Chunks have page_content",
            chunks[0].page_content is not None,
            skip=not LANGCHAIN_AVAILABLE,
        )
        check_result(
            "Chunks have metadata",
            hasattr(chunks[0], "metadata"),
            skip=not LANGCHAIN_AVAILABLE,
        )

    # Test with longer text
    long_text = "This is a longer text. " * 100  # ~2500 characters
    chunks_long = chunker.chunk_text(long_text, metadata)
    check_result(
        "Long text creates multiple chunks",
        len(chunks_long) > 1,
        skip=not LANGCHAIN_AVAILABLE,
    )

    # Test with empty text
    empty_chunks = chunker.chunk_text("", metadata)
    check_result(
        "Empty text returns empty list",
        len(empty_chunks) == 0,
        skip=not LANGCHAIN_AVAILABLE,
    )

    # Test with whitespace-only text
    whitespace_chunks = chunker.chunk_text("   \n\n   ", metadata)
    check_result(
        "Whitespace-only text returns empty list",
        len(whitespace_chunks) == 0,
        skip=not LANGCHAIN_AVAILABLE,
    )
else:
    # Test without LangChain
    check_result(
        "chunk_text returns empty list when LangChain unavailable",
        len(chunker.chunk_text("test", {})) == 0,
        skip=False,
    )


# Test 4: Metadata attachment
print("\n[TEST 4] Metadata Attachment")
print("-" * 70)

if LANGCHAIN_AVAILABLE and chunks:
    first_chunk = chunks[0]
    check_result(
        "Chunk has source_file metadata",
        "source_file" in first_chunk.metadata,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Chunk has file_hash metadata",
        "file_hash" in first_chunk.metadata,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Chunk has chunk_index metadata",
        "chunk_index" in first_chunk.metadata,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Chunk has total_chunks metadata",
        "total_chunks" in first_chunk.metadata,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Chunk has chunk_size metadata",
        "chunk_size" in first_chunk.metadata,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Chunk index starts at 0",
        first_chunk.metadata.get("chunk_index") == 0,
        skip=not LANGCHAIN_AVAILABLE,
    )
    check_result(
        "Total chunks matches list length",
        first_chunk.metadata.get("total_chunks") == len(chunks),
        skip=not LANGCHAIN_AVAILABLE,
    )
else:
    print("[SKIP] Metadata tests (LangChain not available or no chunks)")


# Test 5: Chunk validation
print("\n[TEST 5] Chunk Validation")
print("-" * 70)

if LANGCHAIN_AVAILABLE and chunks_long:
    # Test with valid chunks (use long_text chunks for proper validation)
    is_valid = chunker.validate_chunks(chunks_long)
    check_result("Valid chunks pass validation", is_valid, skip=not LANGCHAIN_AVAILABLE)

    # Test with empty list
    check_result(
        "Empty chunk list fails validation",
        not chunker.validate_chunks([]),
        skip=not LANGCHAIN_AVAILABLE,
    )

    # Test with None
    check_result(
        "None chunks fail validation",
        not chunker.validate_chunks(None),
        skip=not LANGCHAIN_AVAILABLE,
    )
else:
    print("[SKIP] Validation tests (LangChain not available or no chunks)")


# Test 6: Chunk size validation
print("\n[TEST 6] Chunk Size Validation")
print("-" * 70)

if LANGCHAIN_AVAILABLE and chunks_long:
    # Check chunk sizes are reasonable (use long_text chunks)
    all_valid_size = True
    for chunk in chunks_long:
        size = len(chunk.page_content)
        if size < chunker.min_chunk_size or size > chunker.max_chunk_size:
            all_valid_size = False
            break

    check_result("All chunks within size bounds", all_valid_size, skip=not LANGCHAIN_AVAILABLE)

    # Check average chunk size
    if chunks_long:
        avg_size = sum(len(c.page_content) for c in chunks_long) / len(chunks_long)
        check_result(
            f"Average chunk size reasonable ({avg_size:.0f} chars)",
            100 <= avg_size <= 1000,
            skip=not LANGCHAIN_AVAILABLE,
        )
else:
    print("[SKIP] Size validation tests (LangChain not available or no chunks)")


# Test 7: Error handling (fail-soft)
print("\n[TEST 7] Error Handling (Fail-Soft)")
print("-" * 70)

# Test that methods don't crash on errors
try:
    result = chunker.chunk_text(None, {})
    check_result("chunk_text doesn't crash on None", True)
except Exception:
    check_result("chunk_text doesn't crash on None", False)

try:
    result = chunker.validate_chunks(None)
    check_result("validate_chunks doesn't crash on None", True)
except Exception:
    check_result("validate_chunks doesn't crash on None", False)

try:
    result = chunker.validate_chunks([])
    check_result("validate_chunks handles empty list", True)
except Exception:
    check_result("validate_chunks handles empty list", False)


# Test 8: Type hints
print("\n[TEST 8] Type Hints")
print("-" * 70)

# Check chunk_text signature
sig = inspect.signature(chunker.chunk_text)
check_result("chunk_text has type hints", "List" in str(sig.return_annotation))

# Check validate_chunks signature
sig = inspect.signature(chunker.validate_chunks)
check_result("validate_chunks has type hints", "bool" in str(sig.return_annotation))


# Test 9: Documentation
print("\n[TEST 9] Documentation")
print("-" * 70)

check_result(
    "TextChunker class has docstring",
    chunker.__class__.__doc__ is not None and len(chunker.__class__.__doc__) > 50,
)

check_result("chunk_text has docstring", chunker.chunk_text.__doc__ is not None)

check_result("validate_chunks has docstring", chunker.validate_chunks.__doc__ is not None)


# Test 10: Character-based chunking (not tokens)
print("\n[TEST 10] Character-Based Chunking")
print("-" * 70)

if LANGCHAIN_AVAILABLE:
    # Create text with known character count
    test_text = "A" * 1500  # 1500 characters
    test_chunks = chunker.chunk_text(test_text, {})

    if test_chunks:
        # Check that chunks are based on character count
        total_chars = sum(len(c.page_content) for c in test_chunks)
        check_result(
            "Chunking uses character count",
            total_chars >= 1400,
            skip=not LANGCHAIN_AVAILABLE,
        )  # Allow some loss

        # Check chunk sizes are around configured size
        first_chunk_size = len(test_chunks[0].page_content)
        check_result(
            f"First chunk size around {chunker.chunk_size} chars",
            400 <= first_chunk_size <= 600,
            skip=not LANGCHAIN_AVAILABLE,
        )
else:
    print("[SKIP] SKIP: Character-based chunking tests (LangChain not available)")


# Summary
print("\n" + "=" * 70)
print("TEST SUMMARY")
print("=" * 70)
print(f"[PASS] Passed: {tests_passed}")
print(f"[FAIL] Failed: {tests_failed}")
print(f"[SKIP] Skipped: {tests_skipped}")
print(f"Total: {tests_passed + tests_failed + tests_skipped}")

if LANGCHAIN_AVAILABLE:
    print("\n[OK] LangChain is available - Full functionality tested")
else:
    print("\n[WARNING]  LangChain not available - Some tests skipped")
    print("   Install with: pip install langchain langchain-community")

if tests_failed == 0:
    print("\n[OK] ALL TESTS PASSED!")
    print("[PASS] TextChunker implementation is correct")
    print("[PASS] Error handling works (fail-soft)")
    print("[PASS] Metadata attachment verified")
    print("[PASS] Ready for Day 4")
else:
    print(f"\n[FAILED] {tests_failed} TEST(S) FAILED")
    print("Please review and fix the failing tests.")


def test_day3_text_chunking_pytest():
    assert tests_failed == 0
