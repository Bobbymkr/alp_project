# Week 3 Development Plan: PDF Ingestion System

**Project:** Autonomous Learning Partner (ALP)  
**Phase:** Week 3 - Robust Ingestion (Phase 2 begins)  
**Expert Team:** Top 1% Industry Standards  
**Date:** January 1, 2026  
**Status:** 📋 PLANNING COMPLETE - READY FOR IMPLEMENTATION

---

## Executive Summary

Week 3 marks the beginning of **Phase 2: Robust Ingestion**. We will build the core ingestion pipeline that converts PDF documents into a searchable vector database. This is the foundation for the entire RAG (Retrieval-Augmented Generation) system.

**Deliverable:** A production-ready system that successfully converts PDFs to a vector database with fail-soft error handling.

---

## Strategic Architecture Overview

```mermaid
graph TB
    subgraph userInput [User Input Layer]
        A[PDF Files in data/new_books/]
    end
    
    subgraph ingestionPipeline [Ingestion Pipeline]
        B[PDF Parser PyMuPDF]
        C[Text Validator]
        D[Text Chunker LangChain]
        E[Embedding Generator Llama3]
        F[Vector Storage ChromaDB]
    end
    
    subgraph errorHandling [Fail-Soft Layer]
        G[Error Logger]
        H[Failed Files Tracker]
        I[Success Metrics]
    end
    
    subgraph storage [Persistent Storage]
        J[ChromaDB Collection]
        K[Metadata Store]
        L[Processing History]
    end
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> J
    
    B -.error.-> G
    C -.error.-> G
    D -.error.-> G
    E -.error.-> G
    F -.error.-> G
    
    G --> H
    G --> I
    
    F --> K
    F --> L
```

---

## Industry Best Practices Applied

### 1. **Separation of Concerns**
- **Parser Layer:** Handles PDF extraction only
- **Processing Layer:** Handles text chunking and embedding
- **Storage Layer:** Handles vector database operations
- **Error Layer:** Handles all failure scenarios

### 2. **Fail-Soft Architecture**
- No single file failure crashes the system
- All errors logged with context
- Processing continues for remaining files
- Clear success/failure metrics

### 3. **Idempotency**
- Re-running ingestion on same file is safe
- Duplicate detection prevents redundant processing
- Metadata tracks processing history

### 4. **Observability**
- Comprehensive logging at each stage
- Progress tracking for long operations
- Performance metrics collection
- Clear error messages for debugging

### 5. **Testability**
- Each component independently testable
- Mock-friendly interfaces
- Clear input/output contracts

---

## Technical Specifications

### Module: `src/ingest.py`

#### Core Classes

##### 1. `PDFProcessor`
**Responsibility:** Extract text from PDF files

```python
class PDFProcessor:
    """
    Handles PDF text extraction using PyMuPDF.
    Implements fail-soft error handling.
    """
    
    Methods:
    - extract_text(pdf_path: str) -> Optional[str]
    - extract_metadata(pdf_path: str) -> Dict[str, Any]
    - validate_pdf(pdf_path: str) -> bool
    - get_page_count(pdf_path: str) -> int
```

**Key Features:**
- Page-by-page extraction with error recovery
- Metadata extraction (title, author, page count)
- PDF validation before processing
- Handles corrupted/encrypted PDFs gracefully

##### 2. `TextChunker`
**Responsibility:** Split text into optimal chunks for embedding

```python
class TextChunker:
    """
    Splits text into semantically meaningful chunks.
    Uses LangChain RecursiveCharacterTextSplitter.
    """
    
    Methods:
    - chunk_text(text: str, metadata: Dict) -> List[Document]
    - optimize_chunk_size(text: str) -> int
    - validate_chunks(chunks: List[Document]) -> bool
```

**Key Features:**
- Configurable chunk size (default: 500 tokens)
- Configurable overlap (default: 50 tokens)
- Preserves semantic boundaries (paragraphs, sentences)
- Metadata attached to each chunk

##### 3. `EmbeddingGenerator`
**Responsibility:** Convert text chunks to vector embeddings

```python
class EmbeddingGenerator:
    """
    Generates embeddings using HuggingFace models.
    Supports both CPU and GPU execution.
    """
    
    Methods:
    - initialize_model() -> None
    - generate_embeddings(chunks: List[Document]) -> List[List[float]]
    - batch_process(chunks: List[Document], batch_size: int) -> List[List[float]]
    - get_model_info() -> Dict[str, Any]
```

**Key Features:**
- Lazy model loading (only when needed)
- Batch processing for efficiency
- GPU acceleration when available
- Progress tracking for large documents

##### 4. `ChromaDBManager`
**Responsibility:** Manage vector database operations

```python
class ChromaDBManager:
    """
    Handles all ChromaDB operations.
    Manages collections, persistence, and querying.
    """
    
    Methods:
    - initialize_collection() -> None
    - add_documents(chunks: List[Document], embeddings: List[List[float]]) -> bool
    - check_duplicate(file_hash: str) -> bool
    - get_collection_stats() -> Dict[str, Any]
    - backup_collection() -> str
```

**Key Features:**
- Automatic collection creation
- Duplicate detection via file hashing
- Metadata indexing for filtering
- Collection statistics and health checks

##### 5. `IngestionOrchestrator`
**Responsibility:** Coordinate the entire ingestion pipeline

```python
class IngestionOrchestrator:
    """
    Main orchestrator for the ingestion pipeline.
    Coordinates all components and implements fail-soft logic.
    """
    
    Methods:
    - process_directory(directory: str) -> IngestionReport
    - process_single_file(file_path: str) -> ProcessingResult
    - get_pending_files() -> List[str]
    - generate_report() -> IngestionReport
```

**Key Features:**
- Directory scanning and filtering
- Sequential file processing with error isolation
- Comprehensive reporting
- Progress tracking and ETA calculation

---

## Data Flow Architecture

### Stage 1: File Discovery
```
Input: data/new_books/
Process:
  1. Scan directory for PDF files
  2. Filter by extension (.pdf)
  3. Sort by file size (small to large)
  4. Check for duplicates (file hash)
Output: List of files to process
```

### Stage 2: PDF Extraction
```
Input: PDF file path
Process:
  1. Validate PDF structure
  2. Extract text page by page
  3. Extract metadata (title, author, pages)
  4. Calculate file hash for deduplication
Output: Raw text + metadata
Error Handling: Log error, skip file, continue
```

### Stage 3: Text Chunking
```
Input: Raw text + metadata
Process:
  1. Split text using RecursiveCharacterTextSplitter
  2. Create Document objects with metadata
  3. Validate chunk sizes
  4. Attach source information to each chunk
Output: List of Document objects
Error Handling: Log error, skip file, continue
```

### Stage 4: Embedding Generation
```
Input: List of Document objects
Process:
  1. Load embedding model (lazy initialization)
  2. Process in batches (default: 32 chunks)
  3. Generate vector embeddings
  4. Validate embedding dimensions
Output: List of embeddings (vectors)
Error Handling: Log error, skip file, continue
```

### Stage 5: Vector Storage
```
Input: Documents + Embeddings
Process:
  1. Initialize ChromaDB collection
  2. Add documents with embeddings
  3. Store metadata for retrieval
  4. Update processing history
Output: Success confirmation
Error Handling: Log error, skip file, continue
```

### Stage 6: Reporting
```
Input: Processing results
Process:
  1. Count successes and failures
  2. Calculate processing time
  3. Generate statistics
  4. Save report to logs
Output: IngestionReport object
```

---

## Error Handling Strategy

### Fail-Soft Implementation

**Principle:** No single file failure should stop the entire pipeline.

#### Error Categories

##### 1. **File Access Errors**
- File not found
- Permission denied
- File locked by another process

**Response:**
- Log error with file path
- Add to failed_processing.txt
- Continue to next file

##### 2. **PDF Parsing Errors**
- Corrupted PDF structure
- Encrypted/password-protected PDF
- Unsupported PDF version
- Empty PDF

**Response:**
- Log error with PDF details
- Extract partial text if possible
- Add to failed_processing.txt
- Continue to next file

##### 3. **Text Processing Errors**
- Empty text after extraction
- Text encoding issues
- Chunking failures

**Response:**
- Log error with context
- Skip file
- Continue to next file

##### 4. **Embedding Errors**
- Model loading failure
- Out of memory
- CUDA errors (GPU)
- Batch processing timeout

**Response:**
- Log error with stack trace
- Attempt CPU fallback for GPU errors
- Skip file if unrecoverable
- Continue to next file

##### 5. **Database Errors**
- ChromaDB connection failure
- Disk space issues
- Collection corruption

**Response:**
- Log critical error
- Attempt database recovery
- If unrecoverable, stop pipeline gracefully
- Preserve partial results

---

## Configuration Updates

### New `config.yaml` Sections

```yaml
# Ingestion Configuration (NEW for Week 3)
ingestion:
  # File Processing
  supported_formats: [".pdf"]
  max_file_size_mb: 100
  skip_existing: true  # Skip already processed files
  
  # PDF Processing
  pdf_extract_images: false  # Text only for now
  pdf_extract_tables: false  # Future feature
  
  # Performance
  batch_size: 32
  max_workers: 4
  timeout_per_file_seconds: 300  # 5 minutes
  
  # Error Handling
  max_retries: 2
  retry_delay_seconds: 5
  continue_on_error: true  # Fail-soft enabled
  
  # Progress Tracking
  show_progress_bar: true
  log_progress_interval: 10  # Log every 10 files

# Text Processing Configuration (UPDATED)
text_processing:
  chunk_size: 500  # Target tokens per chunk
  chunk_overlap: 50  # Overlap between chunks
  separators: ["\n\n", "\n", ". ", " ", ""]
  min_chunk_size: 100  # Minimum viable chunk
  max_chunk_size: 1000  # Maximum chunk size

# Embedding Configuration (NEW for Week 3)
embedding:
  model_name: "sentence-transformers/all-MiniLM-L6-v2"
  device: "cuda"  # "cuda" or "cpu"
  batch_size: 32
  normalize_embeddings: true
  show_progress: true
```

---

## File Structure

### New Files to Create

```
alp_project/
├── src/
│   ├── ingest.py              # NEW - Main ingestion module
│   └── embedding_models.py    # NEW - Embedding model management
│
├── tests/
│   └── test_week3.py          # NEW - Week 3 test suite
│
├── logs/
│   ├── failed_processing.txt  # NEW - Failed files log
│   └── ingestion_history.json # NEW - Processing history
│
└── WEEK3_REPORT.md            # NEW - Completion report
```

---

## Implementation Plan

### Phase 1: Core Infrastructure (Day 1)

**Task 1.1: Create `src/ingest.py` skeleton**
- Define all classes
- Add docstrings
- Create method signatures
- Add type hints

**Task 1.2: Update `config.yaml`**
- Add ingestion configuration
- Add embedding configuration
- Update text processing settings

**Task 1.3: Create utility functions**
- File hash calculation
- File size validation
- Directory scanning
- Duplicate detection

**Deliverable:** Skeleton code with full documentation

---

### Phase 2: PDF Processing (Day 2)

**Task 2.1: Implement `PDFProcessor` class**
- PDF validation
- Text extraction with PyMuPDF
- Metadata extraction
- Page-by-page processing

**Task 2.2: Error handling for PDFs**
- Corrupted PDF detection
- Encrypted PDF handling
- Empty PDF handling
- Partial extraction on errors

**Task 2.3: Unit tests for PDF processing**
- Test with valid PDF
- Test with corrupted PDF
- Test with empty PDF
- Test with large PDF

**Deliverable:** Working PDF extraction with fail-soft

---

### Phase 3: Text Chunking (Day 3)

**Task 3.1: Implement `TextChunker` class**
- LangChain integration
- RecursiveCharacterTextSplitter setup
- Metadata attachment
- Chunk validation

**Task 3.2: Optimize chunking strategy**
- Test different chunk sizes
- Validate semantic boundaries
- Ensure overlap works correctly

**Task 3.3: Unit tests for chunking**
- Test with short text
- Test with long text
- Test with special characters
- Test chunk metadata

**Deliverable:** Optimized text chunking system

---

### Phase 4: Embedding Generation (Day 4)

**Task 4.1: Implement `EmbeddingGenerator` class**
- HuggingFace model loading
- Batch processing
- GPU/CPU detection
- Progress tracking

**Task 4.2: Model management**
- Lazy loading
- Memory optimization
- Error recovery
- Device switching (GPU to CPU fallback)

**Task 4.3: Unit tests for embeddings**
- Test model loading
- Test batch processing
- Test GPU/CPU modes
- Test error handling

**Deliverable:** Production-ready embedding system

---

### Phase 5: ChromaDB Integration (Day 5)

**Task 5.1: Implement `ChromaDBManager` class**
- Collection initialization
- Document addition
- Duplicate detection
- Metadata indexing

**Task 5.2: Database operations**
- Persistence configuration
- Collection statistics
- Health checks
- Backup integration

**Task 5.3: Unit tests for database**
- Test collection creation
- Test document addition
- Test duplicate detection
- Test metadata queries

**Deliverable:** Fully functional vector database

---

### Phase 6: Pipeline Orchestration (Day 6)

**Task 6.1: Implement `IngestionOrchestrator` class**
- Directory scanning
- File processing loop
- Error isolation
- Progress tracking

**Task 6.2: Reporting system**
- Success/failure counts
- Processing time tracking
- Statistics generation
- Report formatting

**Task 6.3: Integration tests**
- Test full pipeline
- Test with multiple files
- Test with mixed valid/invalid files
- Test fail-soft behavior

**Deliverable:** Complete ingestion pipeline

---

### Phase 7: Testing & Validation (Day 7)

**Task 7.1: Create `test_week3.py`**
- Comprehensive test suite
- All components tested
- Integration tests
- Performance tests

**Task 7.2: Create test PDFs**
- Valid PDF (simple)
- Valid PDF (complex)
- Corrupted PDF
- Empty PDF
- Large PDF (100+ pages)

**Task 7.3: End-to-end testing**
- Process test directory
- Verify database contents
- Check error logs
- Validate statistics

**Deliverable:** 100% test pass rate

---

### Phase 8: Documentation & Polish (Day 8)

**Task 8.1: Create `WEEK3_REPORT.md`**
- Implementation summary
- Test results
- Performance metrics
- Known limitations

**Task 8.2: Update main documentation**
- Update README.md
- Document new features
- Add usage examples
- Update architecture diagrams

**Task 8.3: Code review and cleanup**
- Check all docstrings
- Verify type hints
- Remove debug code
- Optimize imports

**Deliverable:** Production-ready Week 3 delivery

---

## Testing Strategy

### Unit Tests

**Test Coverage Requirements: 90%+**

#### 1. PDF Processing Tests
```python
def test_extract_text_valid_pdf()
def test_extract_text_corrupted_pdf()
def test_extract_text_empty_pdf()
def test_extract_text_encrypted_pdf()
def test_extract_metadata()
def test_validate_pdf()
def test_get_page_count()
```

#### 2. Text Chunking Tests
```python
def test_chunk_short_text()
def test_chunk_long_text()
def test_chunk_with_metadata()
def test_chunk_overlap()
def test_validate_chunks()
def test_empty_text()
```

#### 3. Embedding Tests
```python
def test_initialize_model()
def test_generate_embeddings()
def test_batch_processing()
def test_gpu_mode()
def test_cpu_fallback()
def test_embedding_dimensions()
```

#### 4. Database Tests
```python
def test_initialize_collection()
def test_add_documents()
def test_duplicate_detection()
def test_collection_stats()
def test_persistence()
def test_metadata_indexing()
```

#### 5. Orchestration Tests
```python
def test_process_single_file()
def test_process_directory()
def test_fail_soft_behavior()
def test_progress_tracking()
def test_report_generation()
```

### Integration Tests

#### End-to-End Test Scenarios

**Scenario 1: Happy Path**
- Input: 3 valid PDFs
- Expected: All 3 processed successfully
- Verify: Documents in ChromaDB, metadata correct

**Scenario 2: Mixed Files**
- Input: 2 valid PDFs, 1 corrupted PDF
- Expected: 2 successful, 1 failed (logged)
- Verify: Pipeline continues, error logged

**Scenario 3: Large Document**
- Input: 100+ page PDF
- Expected: Successful processing with progress tracking
- Verify: All pages processed, chunks created

**Scenario 4: Empty Directory**
- Input: Empty new_books directory
- Expected: Graceful handling, no errors
- Verify: Clean exit with appropriate message

**Scenario 5: Duplicate Processing**
- Input: Same PDF processed twice
- Expected: Second run skips duplicate
- Verify: No duplicate entries in database

---

## Performance Targets

### Processing Speed

| Metric | Target | Measurement |
|--------|--------|-------------|
| Small PDF (10 pages) | < 30 seconds | End-to-end |
| Medium PDF (50 pages) | < 2 minutes | End-to-end |
| Large PDF (100 pages) | < 3 minutes | End-to-end |
| Batch (10 PDFs) | < 10 minutes | Total time |

### Resource Usage

| Resource | Target | Notes |
|----------|--------|-------|
| Memory (CPU mode) | < 2GB | Per file |
| Memory (GPU mode) | < 4GB VRAM | Per batch |
| Disk I/O | < 100MB/s | Read speed |
| CPU Usage | < 80% | Average |

### Quality Metrics

| Metric | Target | Validation |
|--------|--------|------------|
| Extraction Accuracy | > 95% | Manual spot check |
| Chunk Quality | > 90% | Semantic coherence |
| Embedding Quality | > 0.8 | Similarity threshold |
| Error Recovery | 100% | Fail-soft tests |

---

## Risk Assessment & Mitigation

### High-Risk Areas

#### Risk 1: Model Download Failure
**Probability:** Medium  
**Impact:** High  
**Mitigation:**
- Pre-download models during setup
- Provide offline model loading
- Clear error messages with instructions

#### Risk 2: Out of Memory (Large PDFs)
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Implement streaming for large files
- Process page-by-page instead of all at once
- Add memory monitoring and warnings

#### Risk 3: ChromaDB Corruption
**Probability:** Low  
**Impact:** High  
**Mitigation:**
- Implement automatic backups before ingestion
- Add database health checks
- Provide recovery procedures

#### Risk 4: Slow Processing Speed
**Probability:** Medium  
**Impact:** Medium  
**Mitigation:**
- Implement batch processing
- Add progress tracking
- Optimize chunk sizes
- Use GPU when available

---

## Success Criteria

### Week 3 is complete when:

✅ **Functional Requirements**
- [ ] PDFs can be processed from `data/new_books/`
- [ ] Text is extracted and chunked correctly
- [ ] Embeddings are generated and stored in ChromaDB
- [ ] Fail-soft error handling works (one bad file doesn't crash system)
- [ ] Failed files are logged to `logs/failed_processing.txt`
- [ ] Processing statistics are generated

✅ **Quality Requirements**
- [ ] All unit tests pass (90%+ coverage)
- [ ] All integration tests pass
- [ ] Code follows project rules (TEAM_RULES.txt)
- [ ] All functions have docstrings and type hints
- [ ] No security vulnerabilities introduced

✅ **Performance Requirements**
- [ ] 100-page PDF processes in < 3 minutes
- [ ] Batch processing works without crashes
- [ ] Memory usage stays within targets
- [ ] Progress tracking provides accurate ETAs

✅ **Documentation Requirements**
- [ ] `WEEK3_REPORT.md` created
- [ ] README.md updated with new features
- [ ] Code comments are clear and helpful
- [ ] Usage examples provided

---

## Integration with Existing System

### Updated `main.py` Menu

```python
# New menu option for Week 3
print("1. Ingest New Books (Process PDFs)")  # ← Implement this
print("2. Chat with Knowledge Base")         # Week 5-6
print("3. Run Consistency Check")            # Week 7-8
print("4. Create Backup")                    # Already works
print("5. View Statistics")                  # Update with ingestion stats
```

### Menu Option 1 Implementation

```python
def handle_ingest_books(self) -> None:
    """Process PDFs from new_books directory."""
    from src.ingest import IngestionOrchestrator
    
    print("\n[Ingesting New Books...]")
    orchestrator = IngestionOrchestrator(self.config)
    
    # Get pending files
    pending = orchestrator.get_pending_files()
    if not pending:
        print("No new books to process")
        return
    
    print(f"Found {len(pending)} PDF(s) to process")
    confirm = input("Start processing? (y/n): ")
    
    if confirm.lower() == 'y':
        report = orchestrator.process_directory()
        print(f"\n✓ Processing complete!")
        print(f"  Successful: {report.success_count}")
        print(f"  Failed: {report.failure_count}")
        print(f"  Time: {report.processing_time:.2f}s")
```

---

## Code Quality Checklist

### Before Committing Code

- [ ] All functions have docstrings
- [ ] All functions have type hints
- [ ] No functions longer than 30 lines (RULE 3)
- [ ] Variable names are descriptive (RULE 1)
- [ ] Comments explain "why" not "what" (RULE 2)
- [ ] All errors are logged, not printed (RULE 7)
- [ ] Fail-soft policy implemented (RULE 6)
- [ ] No plain text secrets (RULE 4)
- [ ] All tests pass (RULE 10)
- [ ] Documentation updated (RULE 12)

---

## Timeline & Milestones

### Week 3 Schedule (8 Days)

| Day | Phase | Deliverable | Status |
|-----|-------|-------------|--------|
| 1 | Core Infrastructure | Skeleton code + config | 📋 Planned |
| 2 | PDF Processing | Working PDF extraction | 📋 Planned |
| 3 | Text Chunking | Optimized chunking | 📋 Planned |
| 4 | Embedding Generation | Embedding system | 📋 Planned |
| 5 | ChromaDB Integration | Vector database | 📋 Planned |
| 6 | Pipeline Orchestration | Full pipeline | 📋 Planned |
| 7 | Testing & Validation | 100% tests pass | 📋 Planned |
| 8 | Documentation & Polish | Week 3 complete | 📋 Planned |

---

## Expert Review Checklist

### Architecture Review
- [ ] Separation of concerns maintained
- [ ] Fail-soft architecture implemented correctly
- [ ] Error handling is comprehensive
- [ ] Performance targets are realistic
- [ ] Code is maintainable and extensible

### Security Review
- [ ] No security vulnerabilities introduced
- [ ] File path sanitization implemented
- [ ] Resource limits enforced
- [ ] Error messages don't leak sensitive info

### Performance Review
- [ ] Batch processing implemented
- [ ] Memory usage optimized
- [ ] GPU acceleration utilized when available
- [ ] Progress tracking doesn't impact performance

### Code Quality Review
- [ ] Follows project rules (TEAM_RULES.txt)
- [ ] Consistent with existing codebase style
- [ ] Well-documented and commented
- [ ] Type hints on all functions
- [ ] Unit tests for all components

---

## Next Steps After Week 3

### Week 4 Preview: ChromaDB Enhancement
- Advanced querying capabilities
- Metadata filtering
- Collection management
- Performance optimization

### Week 5-6 Preview: RAG Pipeline
- Chat interface (CLI)
- Retrieval system
- Answer generation with Llama3
- Source citations

---

## Conclusion

This plan provides a comprehensive roadmap for Week 3 development following top 1% industry standards. The architecture is:

- **Robust:** Fail-soft error handling ensures reliability
- **Scalable:** Batch processing and optimization ready
- **Maintainable:** Clean separation of concerns
- **Testable:** Comprehensive test coverage
- **Observable:** Detailed logging and metrics

**Estimated Effort:** 40-50 hours of development time  
**Complexity:** Medium-High  
**Risk Level:** Low (with proper testing)  
**Success Probability:** 95%+ (following this plan)

---

**Plan Status:** ✅ APPROVED FOR IMPLEMENTATION  
**Next Action:** Begin Phase 1 - Core Infrastructure  
**Team:** Ready to execute  
**Confidence Level:** High

---

*End of Week 3 Development Plan*

