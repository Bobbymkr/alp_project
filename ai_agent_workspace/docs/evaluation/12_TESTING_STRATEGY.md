# ALP Project - Testing Strategy

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Development Team  
**Project Version:** 4.0.0

---

## Executive Summary

This document outlines the testing strategy for ALP, including test types, coverage goals, testing tools, and CI integration requirements.

---

## Testing Philosophy

### Core Principles

1. **Test Pyramid:** Focus on unit tests, supplement with integration and E2E
2. **Fast Feedback:** Tests should run quickly for rapid iteration
3. **Deterministic:** Tests should be reliable and repeatable
4. **Isolated:** Tests should not depend on external state
5. **Meaningful:** Tests should verify behavior, not implementation

### Test Pyramid

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         TEST PYRAMID                                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│                         ┌─────────┐                                     │
│                         │   E2E   │  ~10 tests                          │
│                         │  Tests  │  Full system validation             │
│                         └────┬────┘                                     │
│                              │                                           │
│                    ┌────────┴────────┐                                  │
│                    │   Integration   │  ~25 tests                       │
│                    │      Tests      │  Component interaction           │
│                    └────────┬────────┘                                  │
│                              │                                           │
│              ┌───────────────┴───────────────┐                          │
│              │          Unit Tests           │  ~150 tests              │
│              │     Function-level testing    │  Fast, isolated          │
│              └───────────────────────────────┘                          │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Test Categories

### Unit Tests

**Purpose:** Test individual functions and methods in isolation.

**Location:** `tests/unit/`

**Characteristics:**
- Fast execution (< 100ms per test)
- No external dependencies
- Mock external services
- Test single responsibility

**Example:**
```python
# tests/unit/test_text_chunker.py
import pytest
from src.ingestion.text_chunker import TextChunker

class TestTextChunker:
    @pytest.fixture
    def chunker(self):
        return TextChunker(chunk_size=100, overlap=10)
    
    def test_chunk_empty_text(self, chunker):
        """Empty text should return empty list."""
        result = chunker.chunk("")
        assert result == []
    
    def test_chunk_short_text(self, chunker):
        """Text shorter than chunk size should return single chunk."""
        result = chunker.chunk("Short text")
        assert len(result) == 1
        assert result[0].text == "Short text"
    
    def test_chunk_respects_overlap(self, chunker):
        """Chunks should have specified overlap."""
        text = "A" * 150
        result = chunker.chunk(text)
        assert len(result) == 2
        # Verify overlap exists
        assert result[0].text[-10:] == result[1].text[:10]
    
    @pytest.mark.parametrize("chunk_size,expected_count", [
        (50, 4),
        (100, 2),
        (200, 1),
    ])
    def test_various_chunk_sizes(self, chunk_size, expected_count):
        """Test different chunk sizes."""
        chunker = TextChunker(chunk_size=chunk_size, overlap=0)
        result = chunker.chunk("A" * 150)
        assert len(result) == expected_count
```

---

### Integration Tests

**Purpose:** Test interactions between components.

**Location:** `tests/integration/`

**Characteristics:**
- Moderate execution time (< 5s per test)
- May use real dependencies (database, file system)
- Test component boundaries
- Use test fixtures and cleanup

**Example:**
```python
# tests/integration/test_ingestion_flow.py
import pytest
import tempfile
from pathlib import Path
from src.ingest import IngestionOrchestrator
from src.ingestion.chromadb_manager import ChromaDBManager

class TestIngestionFlow:
    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database for testing."""
        db = ChromaDBManager(persist_directory=str(tmp_path / "chroma"))
        yield db
        db.clear()
    
    @pytest.fixture
    def sample_pdf(self, tmp_path):
        """Create a sample PDF for testing."""
        pdf_path = tmp_path / "test.pdf"
        # Create minimal valid PDF
        pdf_path.write_bytes(b"%PDF-1.4\ntest\n%%EOF")
        return str(pdf_path)
    
    def test_full_ingestion_flow(self, temp_db, sample_pdf):
        """Test complete ingestion from PDF to vector storage."""
        orchestrator = IngestionOrchestrator(db=temp_db)
        
        # Ingest document
        result = orchestrator.process_document(sample_pdf)
        
        # Verify ingestion
        assert result["status"] == "success"
        assert result["chunks"] > 0
        
        # Verify retrieval works
        chunks = temp_db.query("test", top_k=5)
        assert len(chunks) > 0
    
    def test_ingestion_idempotency(self, temp_db, sample_pdf):
        """Ingesting same document twice should not duplicate."""
        orchestrator = IngestionOrchestrator(db=temp_db)
        
        # Ingest twice
        result1 = orchestrator.process_document(sample_pdf)
        result2 = orchestrator.process_document(sample_pdf)
        
        # Second should be skipped
        assert result2["status"] == "skipped"
        
        # Verify no duplicates
        stats = temp_db.get_stats()
        assert stats["document_count"] == 1
```

---

### End-to-End Tests

**Purpose:** Test complete user workflows through the system.

**Location:** `tests/e2e/`

**Characteristics:**
- Longer execution time (< 30s per test)
- Test real user scenarios
- May require full system setup
- Use realistic test data

**Example:**
```python
# tests/e2e/test_chat_flow.py
import pytest
from fastapi.testclient import TestClient
from api.app import app

@pytest.fixture
def client():
    """Create test client with authentication."""
    client = TestClient(app)
    client.headers["X-API-Key"] = "test-api-key"
    return client

class TestChatFlow:
    def test_complete_chat_workflow(self, client, sample_documents):
        """Test full chat workflow from ingestion to answer."""
        # 1. Ingest documents
        ingest_response = client.post("/ingest")
        assert ingest_response.status_code == 200
        
        # 2. Submit question
        chat_response = client.post("/chat", json={
            "question": "What is this document about?",
            "top_k": 5
        })
        assert chat_response.status_code == 200
        
        # 3. Verify response
        data = chat_response.json()
        assert "answer" in data
        assert len(data["sources"]) > 0
        assert data["confidence"] > 0.5
    
    def test_error_handling_workflow(self, client):
        """Test error handling in chat flow."""
        # Chat without ingestion should handle gracefully
        response = client.post("/chat", json={
            "question": "What is machine learning?"
        })
        
        # Should return informative error, not crash
        assert response.status_code in [200, 404]
        if response.status_code == 404:
            assert "knowledge base" in response.json()["error"]["message"].lower()
```

---

## Test Coverage

### Coverage Goals

| Category | Current | Target | Deadline |
|----------|---------|--------|----------|
| Overall | 75% | 85% | Q2 2026 |
| Core Modules | 80% | 90% | Q2 2026 |
| API Routes | 75% | 85% | Q2 2026 |
| Security | 88% | 95% | Q1 2026 |

### Coverage by Module

| Module | Current | Target | Priority |
|--------|---------|--------|----------|
| src/chat.py | 82% | 90% | High |
| src/ingest.py | 78% | 90% | High |
| src/security.py | 88% | 95% | Critical |
| src/business_logic.py | 65% | 85% | Medium |
| src/perspective/extractor.py | 75% | 85% | Medium |
| src/perspective/conflict.py | 70% | 85% | Medium |
| api/routers/chat.py | 80% | 90% | High |

### Running Coverage

```bash
# Run with coverage report
pytest --cov=src --cov-report=term-missing

# Generate HTML report
pytest --cov=src --cov-report=html

# Fail if below threshold
pytest --cov=src --cov-fail-under=80
```

---

## Test Fixtures

### Common Fixtures

```python
# tests/fixtures/common.py
import pytest
import tempfile
from pathlib import Path

@pytest.fixture
def temp_directory():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

@pytest.fixture
def sample_config():
    """Provide sample configuration for testing."""
    return {
        "model": {
            "llm_model_name": "test-model",
            "embedding_device": "cpu"
        },
        "rag": {
            "retrieval_top_k": 5,
            "similarity_threshold": 0.7
        }
    }

@pytest.fixture
def mock_embedding():
    """Provide mock embedding vector."""
    return [0.1] * 384  # all-MiniLM-L6-v2 dimension

@pytest.fixture
def sample_document():
    """Provide sample document for testing."""
    return {
        "id": "test-doc-123",
        "content": "This is test document content.",
        "metadata": {
            "source": "test.pdf",
            "page": 1
        }
    }
```

### Perspective Test Fixtures

```python
# tests/fixtures/perspective_fixtures.py
import pytest

@pytest.fixture
def sample_perspectives():
    """Provide sample perspectives for testing."""
    return [
        {
            "stance": "pro",
            "content": "Remote work increases productivity.",
            "confidence": 0.85,
            "source": "study1.pdf"
        },
        {
            "stance": "con",
            "content": "Remote work can lead to isolation.",
            "confidence": 0.78,
            "source": "study2.pdf"
        }
    ]

@pytest.fixture
def sample_conflict():
    """Provide sample conflict for testing."""
    return {
        "id": "conflict-123",
        "topic": "Remote work impact",
        "perspectives": [
            {"stance": "pro", "confidence": 0.85},
            {"stance": "con", "confidence": 0.78}
        ],
        "agreement_score": 0.35
    }
```

---

## Mocking Strategy

### What to Mock

| Component | Mock? | Reason |
|-----------|-------|--------|
| LLM generation | Yes | Slow, non-deterministic |
| Embedding models | Yes | Slow, large |
| File system | Sometimes | Use temp directories |
| Database | Sometimes | Use test database |
| External APIs | Yes | Network dependency |

### Mocking Examples

```python
# tests/unit/test_chat_with_mocks.py
from unittest.mock import Mock, patch, MagicMock
import pytest

class TestChatEngine:
    @patch('src.chat.engine.SentenceTransformer')
    @patch('src.chat.engine.ChromaDB')
    def test_ask_question_success(self, mock_db, mock_transformer):
        """Test chat with mocked dependencies."""
        # Setup mocks
        mock_transformer.return_value.encode.return_value = [[0.1] * 384]
        mock_db.return_value.query.return_value = [
            {"text": "Context text", "source": "test.pdf"}
        ]
        
        # Test
        engine = ChatEngine(config={})
        result = engine.ask_question("What is AI?")
        
        # Assert
        assert "answer" in result
        mock_db.return_value.query.assert_called_once()
    
    @patch('src.chat.generator.LLM')
    def test_generation_timeout(self, mock_llm):
        """Test handling of generation timeout."""
        mock_llm.return_value.generate.side_effect = TimeoutError()
        
        engine = ChatEngine(config={})
        
        with pytest.raises(GenerationError):
            engine.ask_question("What is AI?")
```

---

## CI Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.8', '3.9', '3.10', '3.11']
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
      
      - name: Run linting
        run: |
          ruff check src/ tests/
          black --check src/ tests/
      
      - name: Run type checking
        run: mypy src/
      
      - name: Run tests with coverage
        run: pytest --cov=src --cov-report=xml --cov-fail-under=75
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

### Test Stages

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        CI TEST PIPELINE                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐          │
│   │  Lint   │────▶│  Type   │────▶│  Unit   │────▶│Integration│        │
│   │ Check   │     │ Check   │     │ Tests   │     │  Tests    │        │
│   └─────────┘     └─────────┘     └─────────┘     └─────────┘          │
│        │               │               │               │                │
│        ▼               ▼               ▼               ▼                │
│   ~30 seconds     ~60 seconds    ~2 minutes      ~5 minutes            │
│                                                                          │
│   Total Pipeline Time: ~8 minutes                                       │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Test Data Management

### Test Data Location

```
tests/
├── test_documents/     # Sample PDFs for testing
│   ├── simple.pdf
│   ├── complex.pdf
│   └── corrupted.pdf
├── test_audio/         # Sample audio files
│   └── sample.mp3
└── fixtures/           # Test fixtures and data
    ├── documents.json
    └── expected_results.json
```

### Creating Test Documents

```python
# tests/create_test_pdfs.py
from reportlab.pdfgen import canvas
from pathlib import Path

def create_test_pdf(output_path: str, content: str):
    """Create a simple PDF for testing."""
    c = canvas.Canvas(output_path)
    c.drawString(100, 750, content)
    c.save()

def create_all_test_documents():
    """Create all test documents."""
    test_dir = Path("tests/test_documents")
    test_dir.mkdir(exist_ok=True)
    
    create_test_pdf(
        str(test_dir / "simple.pdf"),
        "This is a simple test document."
    )
    
    create_test_pdf(
        str(test_dir / "multi_page.pdf"),
        "Page 1 content\n" * 100  # Multi-page
    )
```

---

## Performance Testing

### Load Testing

```python
# tests/performance/test_load.py
import pytest
import time
from concurrent.futures import ThreadPoolExecutor

class TestPerformance:
    def test_query_latency(self, client):
        """Query latency should be under 10 seconds."""
        start = time.time()
        response = client.post("/chat", json={
            "question": "What is AI?"
        })
        latency = time.time() - start
        
        assert response.status_code == 200
        assert latency < 10.0  # 10 second max
    
    def test_concurrent_queries(self, client):
        """Handle 10 concurrent queries."""
        def make_query():
            return client.post("/chat", json={
                "question": "Test question"
            })
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_query) for _ in range(10)]
            results = [f.result() for f in futures]
        
        success_count = sum(1 for r in results if r.status_code == 200)
        assert success_count >= 8  # Allow some failures
```

---

## Best Practices

### Writing Good Tests

1. **Follow AAA Pattern**
```python
def test_document_processing():
    # Arrange
    doc = create_test_document()
    processor = DocumentProcessor()
    
    # Act
    result = processor.process(doc)
    
    # Assert
    assert result.status == "success"
```

2. **One Assertion Per Test (When Possible)**
```python
# Good
def test_chunk_count():
    assert len(chunks) == 5

def test_chunk_size():
    assert all(len(c) <= 100 for c in chunks)

# Avoid
def test_chunks():
    assert len(chunks) == 5
    assert all(len(c) <= 100 for c in chunks)
```

3. **Use Descriptive Names**
```python
# Good
def test_returns_empty_list_when_document_has_no_text():
    ...

# Bad
def test_empty():
    ...
```

---

## Test Maintenance

### Regular Tasks

| Task | Frequency | Owner |
|------|-----------|-------|
| Update test dependencies | Monthly | DevOps |
| Review flaky tests | Weekly | QA |
| Coverage report review | Weekly | Team |
| Test data cleanup | Monthly | Dev |

### Handling Flaky Tests

1. Identify and tag flaky tests
2. Quarantine for investigation
3. Fix root cause
4. Re-enable with monitoring

```python
@pytest.mark.flaky(reruns=3, reruns_delay=2)
def test_network_dependent():
    """Flaky test with retry logic."""
    ...
```

---

## Conclusion

A comprehensive testing strategy is essential for maintaining code quality as ALP grows. The current 75% coverage should be improved to 85% by focusing on critical paths and edge cases. CI integration ensures consistent quality checks on every commit.

---

**Prepared by:** ALP Evaluation Team  
**Review Date:** February 2026

---

*Related Documents:*
- [Developer Onboarding](09_DEVELOPER_ONBOARDING.md)
- [Code Quality Report](11_CODE_QUALITY_REPORT.md)
- [Technical Debt](08_TECHNICAL_DEBT.md)
