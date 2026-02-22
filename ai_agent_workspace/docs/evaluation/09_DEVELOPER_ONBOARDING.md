# ALP Project - Developer Onboarding Guide

**Document Version:** 1.0.0  
**Date:** February 2026  
**Classification:** Internal - Development Team  
**Project Version:** 4.0.0

---

## Welcome to ALP

Welcome to the ALP (Autonomous Learning Partner) development team! This guide will help you get up and running quickly.

---

## Quick Start (15 minutes)

### Prerequisites

| Requirement | Version | Check Command |
|-------------|---------|---------------|
| Python | 3.8+ | `python --version` |
| Git | 2.0+ | `git --version` |
| pip | 21.0+ | `pip --version` |
| (Optional) Node.js | 18+ | `node --version` |

### One-Time Setup

```bash
# 1. Clone the repository
git clone https://github.com/Bobbymkr/alp.git
cd alp

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. Install dependencies
pip install -e ".[dev]"

# 5. Set up environment variables
cp .env.example .env
# Edit .env with your settings

# 6. Verify installation
pytest tests/ -v --collect-only
```

### First Run

```bash
# Start the CLI
alp

# Or start the API server
alp-api
```

---

## Project Structure

### Directory Layout

```
alp/
├── api/                    # FastAPI backend
│   ├── app.py             # Main application entry
│   ├── security.py        # Authentication
│   ├── routers/           # API endpoints
│   ├── validators/        # Request validation
│   └── middleware/        # Request middleware
│
├── src/                   # Core application
│   ├── chat.py           # Chat engine (RAG)
│   ├── ingest.py         # Document processing
│   ├── security.py       # Security layer
│   ├── analytics.py      # Monitoring
│   ├── business_logic.py # Main operations
│   ├── cli.py            # Command-line interface
│   │
│   ├── ingestion/        # Ingestion pipeline
│   │   ├── pipeline.py
│   │   ├── pdf_processor.py
│   │   ├── text_chunker.py
│   │   ├── embedding_generator.py
│   │   ├── chromadb_manager.py
│   │   └── vision/       # Vision-based loaders
│   │
│   ├── chat/             # Chat components
│   │   ├── engine.py
│   │   ├── retriever.py
│   │   ├── generator.py
│   │   └── prompts.py
│   │
│   ├── perspective/      # Multi-perspective engine
│   │   ├── extractor.py
│   │   ├── confidence.py
│   │   ├── conflict.py
│   │   └── domain.py
│   │
│   ├── learning/         # Learning system
│   │   ├── goal_engine.py
│   │   ├── source_manager.py
│   │   └── evaluator.py
│   │
│   ├── retriever/        # Retrieval components
│   ├── migration/        # Database migrations
│   ├── core/             # Core utilities
│   └── utils/            # Helper functions
│
├── frontend-v2/          # TypeScript frontend (recommended)
│   ├── src/
│   │   ├── components/   # UI components
│   │   ├── core/         # Core utilities
│   │   └── views/        # Page views
│   └── package.json
│
├── tests/                # Test suites
│   ├── unit/            # Unit tests
│   ├── integration/     # Integration tests
│   └── e2e/             # End-to-end tests
│
├── data/                 # Data storage
│   ├── new_books/       # Documents to process
│   ├── chroma_db/       # Vector database
│   └── backups/         # Encrypted backups
│
├── docs/                 # Documentation
├── config.yaml          # Main configuration
├── pyproject.toml       # Python package config
└── main.py              # Entry point
```

---

## Development Workflow

### Daily Development

```bash
# 1. Pull latest changes
git pull origin main

# 2. Create feature branch
git checkout -b feature/your-feature-name

# 3. Make changes and test
pytest tests/

# 4. Run linting
black src/ tests/
ruff check src/ tests/

# 5. Run type checking
mypy src/

# 6. Commit changes
git add .
git commit -m "feat: your feature description"

# 7. Push and create PR
git push origin feature/your-feature-name
```

### Branch Naming Convention

| Prefix | Purpose | Example |
|--------|---------|---------|
| `feat/` | New feature | `feat/add-export-api` |
| `fix/` | Bug fix | `fix/memory-leak` |
| `docs/` | Documentation | `docs/api-reference` |
| `refactor/` | Code refactoring | `refactor/chat-engine` |
| `test/` | Testing | `test/integration-suite` |

### Commit Message Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

**Examples:**
```
feat(chat): add streaming response support
fix(ingest): resolve PDF encoding issues
docs(api): update endpoint documentation
```

---

## Code Style Guide

### Python Style

We follow PEP 8 with some modifications:

```python
# Good: Clear function with type hints
def process_document(
    file_path: str,
    chunk_size: int = 500,
    skip_existing: bool = True,
) -> dict[str, Any]:
    """
    Process a document and store in vector database.
    
    Args:
        file_path: Path to the document file
        chunk_size: Size of text chunks
        skip_existing: Skip already processed files
    
    Returns:
        Dictionary with processing results
    """
    # Implementation
    pass
```

### Code Formatting

```bash
# Format code
black src/ tests/

# Check formatting
black --check src/ tests/

# Lint code
ruff check src/ tests/

# Fix lint issues
ruff check --fix src/ tests/
```

### Type Hints

```python
# Required for all public functions
def get_document(id: str) -> Document | None:
    ...

# Use typing module for complex types
from typing import Any

def process_batch(items: list[dict[str, Any]]) -> list[str]:
    ...
```

### Documentation Strings

```python
def calculate_confidence(
    vector_similarity: float,
    source_authority: float,
    extraction_quality: float,
) -> float:
    """
    Calculate confidence score for a perspective.
    
    Uses weighted combination of vector similarity,
    source authority, and extraction quality.
    
    Args:
        vector_similarity: Score from 0-1
        source_authority: Score from 0-1
        extraction_quality: Score from 0-1
    
    Returns:
        Confidence score from 0-1
    
    Raises:
        ValueError: If any input is out of range
    """
    if not all(0 <= x <= 1 for x in [vector_similarity, source_authority, extraction_quality]):
        raise ValueError("All inputs must be between 0 and 1")
    
    return (
        0.25 * vector_similarity +
        0.30 * source_authority +
        0.25 * extraction_quality +
        0.20 * perspective_clarity
    )
```

---

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_chat.py

# Run specific test
pytest tests/unit/test_chat.py::test_ask_question

# Run with verbose output
pytest -v

# Run only unit tests
pytest tests/unit/

# Run integration tests
pytest tests/integration/
```

### Writing Tests

```python
# tests/unit/test_example.py
import pytest
from src.example import process_document

class TestProcessDocument:
    """Tests for document processing."""
    
    def test_process_valid_pdf(self, tmp_path):
        """Test processing a valid PDF file."""
        # Arrange
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"fake pdf content")
        
        # Act
        result = process_document(str(pdf_path))
        
        # Assert
        assert result["status"] == "success"
        assert result["chunks"] > 0
    
    def test_process_invalid_file_raises(self, tmp_path):
        """Test that invalid files raise appropriate error."""
        invalid_path = tmp_path / "invalid.xyz"
        invalid_path.write_bytes(b"invalid content")
        
        with pytest.raises(ValueError, match="Unsupported format"):
            process_document(str(invalid_path))
    
    @pytest.mark.parametrize("chunk_size,expected_count", [
        (256, 10),
        (512, 5),
        (1024, 3),
    ])
    def test_chunk_sizes(self, chunk_size, expected_count):
        """Test different chunk sizes."""
        result = process_document("test.pdf", chunk_size=chunk_size)
        assert len(result["chunks"]) == expected_count
```

### Test Fixtures

```python
# tests/fixtures/common.py
import pytest
from src.chat import ChatEngine

@pytest.fixture
def chat_engine():
    """Create a chat engine for testing."""
    config = load_test_config()
    engine = ChatEngine(config)
    yield engine
    engine.cleanup()

@pytest.fixture
def sample_document():
    """Create a sample document for testing."""
    return {
        "id": "test-123",
        "content": "This is test content.",
        "metadata": {"source": "test.pdf"}
    }
```

---

## API Development

### Adding a New Endpoint

1. **Create the router file** (if new module):

```python
# api/routers/new_feature.py
from fastapi import APIRouter, Depends
from api.core.dependencies import get_current_user

router = APIRouter(prefix="/new-feature", tags=["New Feature"])

@router.get("/")
async def list_items(user = Depends(get_current_user)):
    """List all items."""
    return {"items": []}

@router.post("/")
async def create_item(item: ItemCreate, user = Depends(get_current_user)):
    """Create a new item."""
    return {"id": "new-id", **item.dict()}
```

2. **Register the router** in `api/app.py`:

```python
from api.routers import new_feature

app.include_router(new_feature.router)
```

3. **Add validation** in `api/validators/`:

```python
# api/validators/new_feature.py
from pydantic import BaseModel, Field

class ItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(None, max_length=500)
```

4. **Write tests**:

```python
# tests/unit/test_new_feature.py
def test_create_item(client):
    response = client.post("/new-feature/", json={"name": "Test"})
    assert response.status_code == 200
```

---

## Debugging

### Using the Debugger

```python
# Add breakpoint
import pdb; pdb.set_trace()

# Or use breakpoint() (Python 3.7+)
breakpoint()
```

### Logging

```python
from src.utils import get_logger

logger = get_logger(__name__)

logger.debug("Detailed debugging information")
logger.info("General information")
logger.warning("Warning message")
logger.error("Error occurred")
logger.exception("Exception with traceback")
```

### Common Issues

| Issue | Solution |
|-------|----------|
| Import errors | `export PYTHONPATH=$PWD:$PYTHONPATH` |
| ChromaDB not found | Run ingestion first: `alp --ingest-only` |
| CUDA out of memory | Set `embedding_device: cpu` in config |
| API auth fails | Check `ALP_API_KEY` environment variable |

---

## Your First Pull Request

### Recommended First Tasks

1. **Documentation improvements**
   - Fix typos in docs
   - Add missing docstrings
   - Improve code comments

2. **Test improvements**
   - Add missing test cases
   - Improve test coverage

3. **Small bug fixes**
   - Look for `TODO` comments
   - Check GitHub issues

### PR Checklist

- [ ] Code follows style guide
- [ ] Tests pass locally
- [ ] Coverage maintained or improved
- [ ] Documentation updated
- [ ] Commit messages follow convention
- [ ] PR description explains changes

---

## Useful Commands Reference

| Command | Purpose |
|---------|---------|
| `alp` | Start CLI interface |
| `alp-api` | Start API server |
| `pytest` | Run tests |
| `pytest --cov` | Run tests with coverage |
| `black src/` | Format code |
| `ruff check src/` | Lint code |
| `mypy src/` | Type check |
| `pip install -e ".[dev]"` | Install dev dependencies |

---

## Getting Help

### Resources

| Resource | Location |
|----------|----------|
| Architecture docs | `docs/development/architecture.md` |
| API documentation | `http://localhost:8000/docs` |
| Configuration reference | `config.yaml` |
| Security checklist | `docs/SECURITY_CHECKLIST.md` |

### Contacts

| Topic | Contact |
|-------|---------|
| General questions | GitHub Discussions |
| Bug reports | GitHub Issues |
| Security issues | security@example.com |

---

## Onboarding Checklist

- [ ] Repository cloned and dependencies installed
- [ ] Development environment configured
- [ ] Successfully ran test suite
- [ ] Started local API server
- [ ] Reviewed architecture documentation
- [ ] Made first small contribution

---

**Welcome aboard!**

---

*Related Documents:*
- [API Reference](10_API_REFERENCE.md)
- [Code Quality Report](11_CODE_QUALITY_REPORT.md)
- [Testing Strategy](12_TESTING_STRATEGY.md)
- [Technical Architecture](05_TECHNICAL_ARCHITECTURE.md)
