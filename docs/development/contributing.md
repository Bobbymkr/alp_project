# Contributing to ALP

Thank you for your interest in contributing to ALP!

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- Node.js 18+ (for frontend work)

### Setup Development Environment

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR-USERNAME/alp.git
cd alp

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate    # Windows

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run tests
pytest tests/ -v
```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/bug-description
```

### 2. Make Changes

- Write clean, documented code
- Follow existing code style
- Add tests for new features
- Update documentation

### 3. Test Your Changes

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/test_chat.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Check code style
black src/ tests/
flake8 src/ tests/

# Type checking
mypy src/
```

### 4. Commit Changes

```bash
git add .
git commit -m "feat: add new feature description"
```

Commit message format:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `test:` Tests
- `refactor:` Code refactoring
- `style:` Formatting

### 5. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## Code Standards

### Python Style

- Follow PEP 8
- Use type hints
- Write docstrings
- Maximum line length: 100 characters

Example:
```python
def process_document(file_path: str, config: Dict[str, Any]) -> ProcessingResult:
    """
    Process a single document.
    
    Args:
        file_path: Path to the document
        config: Configuration dictionary
        
    Returns:
        ProcessingResult with success status
        
    Raises:
        FileNotFoundError: If file doesn't exist
    """
    pass
```

### Testing

- Write tests for all new features
- Aim for 80%+ coverage
- Use pytest fixtures
- Mock external dependencies

Example:
```python
def test_document_ingestion(mock_store):
    """Test PDF ingestion workflow."""
    result = ingest_document("test.pdf")
    assert result.success is True
    assert result.chunks_created > 0
```

## Areas for Contribution

### High Priority

1. **Performance Optimization**
   - Faster embedding generation
   - Optimized retrieval
   - Caching improvements

2. **New Features**
   - Additional document formats
   - Better citation handling
   - Enhanced analytics

3. **Documentation**
   - User guides
   - API documentation
   - Tutorial videos

### Medium Priority

1. **UI/UX Improvements**
   - Frontend enhancements
   - Better error messages
   - Mobile responsiveness

2. **Integrations**
   - More LLM providers
   - Cloud storage backends
   - Authentication systems

### Documentation Contributions

- Fix typos
- Clarify instructions
- Add examples
- Translate to other languages

## Questions?

- Open an issue for discussion
- Join our Discord community
- Email: contributors@alp-project.org

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
