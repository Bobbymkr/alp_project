"""
Day 1 Skeleton Verification Test
Tests that all components are properly structured and can be instantiated.
"""

import sys
import os
from src.utils import load_config, setup_logging
from src.ingest import (
    PDFProcessor,
    TextChunker,
    EmbeddingGenerator,
    ChromaDBManager,
    IngestionOrchestrator,
    ProcessingResult,
    IngestionReport
)

print("=" * 70)
print("DAY 1 SKELETON VERIFICATION TEST")
print("=" * 70)

# Test 1: Load configuration
print("\n[TEST 1] Loading configuration...")
try:
    config = load_config()
    print("✓ PASS: Configuration loaded successfully")
    print(f"  Version: {config.get('system', {}).get('version', 'unknown')}")
    
    # Check ingestion section exists
    if 'ingestion' in config:
        print("✓ PASS: Ingestion configuration section found")
    else:
        print("✗ FAIL: Ingestion configuration section missing")
        sys.exit(1)
except Exception as e:
    print(f"✗ FAIL: Configuration loading error - {e}")
    sys.exit(1)

# Test 2: Setup logging
print("\n[TEST 2] Setting up logging...")
try:
    logger = setup_logging(config)
    print("✓ PASS: Logging system initialized")
except Exception as e:
    print(f"✗ FAIL: Logging setup error - {e}")
    sys.exit(1)

# Test 3: Instantiate PDFProcessor
print("\n[TEST 3] Creating PDFProcessor instance...")
try:
    pdf_processor = PDFProcessor(config, logger)
    print("✓ PASS: PDFProcessor instantiated")
    print(f"  Class: {pdf_processor.__class__.__name__}")
except Exception as e:
    print(f"✗ FAIL: PDFProcessor instantiation error - {e}")
    sys.exit(1)

# Test 4: Instantiate TextChunker
print("\n[TEST 4] Creating TextChunker instance...")
try:
    text_chunker = TextChunker(config, logger)
    print("✓ PASS: TextChunker instantiated")
    print(f"  Chunk size: {text_chunker.chunk_size} characters")
    print(f"  Chunk overlap: {text_chunker.chunk_overlap} characters")
except Exception as e:
    print(f"✗ FAIL: TextChunker instantiation error - {e}")
    sys.exit(1)

# Test 5: Instantiate EmbeddingGenerator
print("\n[TEST 5] Creating EmbeddingGenerator instance...")
try:
    embedding_gen = EmbeddingGenerator(config, logger)
    print("✓ PASS: EmbeddingGenerator instantiated")
    print(f"  Model: {embedding_gen.model_name}")
    print(f"  Device: {embedding_gen.device}")
    print(f"  Batch size: {embedding_gen.batch_size}")
    
    # Verify it's NOT Llama3
    if 'llama' in embedding_gen.model_name.lower():
        print("✗ FAIL: Model is Llama3 (should be sentence-transformers)")
        sys.exit(1)
    else:
        print("✓ PASS: Correct model (sentence-transformers)")
except Exception as e:
    print(f"✗ FAIL: EmbeddingGenerator instantiation error - {e}")
    sys.exit(1)

# Test 6: Instantiate ChromaDBManager
print("\n[TEST 6] Creating ChromaDBManager instance...")
try:
    chromadb_mgr = ChromaDBManager(config, logger)
    print("✓ PASS: ChromaDBManager instantiated")
    print(f"  Collection: {chromadb_mgr.collection_name}")
    print(f"  Persist dir: {chromadb_mgr.persist_directory}")
    print(f"  Distance metric: {chromadb_mgr.distance_metric}")
except Exception as e:
    print(f"✗ FAIL: ChromaDBManager instantiation error - {e}")
    sys.exit(1)

# Test 7: Instantiate IngestionOrchestrator
print("\n[TEST 7] Creating IngestionOrchestrator instance...")
try:
    orchestrator = IngestionOrchestrator(config, logger)
    print("✓ PASS: IngestionOrchestrator instantiated")
    print(f"  New books dir: {orchestrator.new_books_dir}")
    print(f"  Max file size: {orchestrator.max_file_size_mb} MB")
    print(f"  Skip existing: {orchestrator.skip_existing}")
except Exception as e:
    print(f"✗ FAIL: IngestionOrchestrator instantiation error - {e}")
    sys.exit(1)

# Test 8: Test dataclasses
print("\n[TEST 8] Testing dataclasses...")
try:
    result = ProcessingResult(
        success=True,
        file_path="test.pdf",
        chunks_created=10,
        processing_time=1.5
    )
    print("✓ PASS: ProcessingResult dataclass works")
    
    report = IngestionReport(
        success_count=5,
        failure_count=1,
        total_files=6,
        total_chunks=50,
        processing_time=10.5
    )
    print("✓ PASS: IngestionReport dataclass works")
except Exception as e:
    print(f"✗ FAIL: Dataclass error - {e}")
    sys.exit(1)

# Test 9: Verify utility functions
print("\n[TEST 9] Testing new utility functions...")
try:
    from src.utils import (
        calculate_file_hash,
        load_processing_history,
        save_processing_history,
        add_processing_record
    )
    print("✓ PASS: All new utility functions imported")
    
    # Test processing history
    history = load_processing_history()
    print(f"✓ PASS: Processing history loaded (version: {history.get('version')})")
except Exception as e:
    print(f"✗ FAIL: Utility function error - {e}")
    sys.exit(1)

# Test 10: Verify config structure
print("\n[TEST 10] Verifying config structure...")
try:
    # Check ingestion config
    ingestion = config.get('ingestion', {})
    required_keys = ['supported_formats', 'max_file_size_mb', 'skip_existing', 
                     'continue_on_error', 'show_progress_bar']
    
    missing = [key for key in required_keys if key not in ingestion]
    if missing:
        print(f"✗ FAIL: Missing config keys: {missing}")
        sys.exit(1)
    else:
        print("✓ PASS: All required ingestion config keys present")
    
    # Check text_processing has min/max chunk sizes
    text_proc = config.get('text_processing', {})
    if 'min_chunk_size' in text_proc and 'max_chunk_size' in text_proc:
        print("✓ PASS: Text processing config includes min/max chunk sizes")
    else:
        print("✗ FAIL: Text processing config missing min/max chunk sizes")
        sys.exit(1)
except Exception as e:
    print(f"✗ FAIL: Config verification error - {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("DAY 1 SKELETON VERIFICATION COMPLETE")
print("=" * 70)
print("\n✓ All tests passed!")
print("✓ Skeleton structure is correct")
print("✓ Ready for Day 2 implementation (PDF Processing)")
print("\nNext Steps:")
print("  - Day 2: Implement PDFProcessor class")
print("  - Day 3: Implement TextChunker class")
print("  - Day 4: Implement EmbeddingGenerator class")
print("  - Day 5: Implement ChromaDBManager class")
print("  - Day 6: Implement IngestionOrchestrator class")

