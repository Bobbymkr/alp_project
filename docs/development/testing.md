# Testing Guide

This document explains how to test ALP code.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers
**Related Documents:** [API Development](api-development.md), [Architecture](architecture.md)

---

## Table of Contents

1. [Test Structure](#test-structure)
2. [Run Tests](#run-tests)
3. [Write Tests](#write-tests)
4. [CI/CD](#cicd)

---

## Test Structure

### Test Directory

```
alp/
  tests/
    test_ingest.py
    test_chat.py
    test_api.py
    test_security.py
    fixtures/
      sample.pdf
      sample.txt
```

### Test File Naming

- Prefix: test_
- Suffix: .py
- Example: test_chat.py

---

## Run Tests

### Run All Tests

```bash
pytest tests/
```

### Run Specific File

```bash
pytest tests/test_ingest.py
pytest tests/test_chat.py
pytest tests/test_api.py
```

### Run with Coverage

```bash
pytest --cov=src tests/
pytest --cov=src --cov-report=html tests/
```

### Run Specific Test

```bash
pytest tests/test_chat.py::test_basic_chat
```

---

## Write Tests

### Unit Test Example

In tests/test_utils.py:

```python
import pytest
from src.utils import clean_text, count_words

def test_clean_text():
    """Test text cleaning."""
    text = "  Hello   World  "
    result = clean_text(text)
    assert result == "Hello World"

def test_count_words():
    """Test word counting."""
    text = "One two three"
    count = count_words(text)
    assert count == 3

def test_empty_text():
    """Test empty input."""
    result = clean_text("")
    assert result == ""
```

### Integration Test Example

In tests/test_api.py:

```python
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)

def test_health():
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_chat():
    """Test chat endpoint."""
    response = client.post(
        "/chat",
        json={"query": "What is AI?"},
        headers={"X-API-Key": "test-key"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "sources" in data
```

### Mocking Example

```python
from unittest.mock import patch
import pytest

@patch("src.chat.get_embedding")
def test_chat_with_mocked_embedding(mock_get):
    """Test chat with mocked embedding."""
    mock_get.return_value = [0.1, 0.2, 0.3]

    result = chat_with_knowledge_base("test question")

    assert result["success"] == True
    mock_get.assert_called_once()
```

---

## CI/CD

### GitHub Actions

In .github/workflows/tests.yml:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -e .
          pip install -e ".[dev]"

      - name: Run tests
        run: |
          pytest --cov=src tests/

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Related Documents

- [API Development](api-development.md) - API development guide
- [Architecture](architecture.md) - System architecture
