# API Development Guide

This document explains how to extend the ALP API.

**Last Updated:** February 2025
**Version:** 4.0.0
**Audience:** Developers
**Related Documents:** [API Examples](api-examples.md), [Testing](testing.md)

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Add New Endpoint](#add-new-endpoint)
3. [Testing](#testing)
4. [Documentation](#documentation)

---

## Project Structure

### File Layout

```
alp/
  api/
    app.py           # Main FastAPI app
    models.py        # Request/response models
  src/
    chat.py          # Chat engine
    ingest.py        # Ingestion
    ...
  tests/
    test_api.py      # API tests
    ...
```

### Key Files

| File | Purpose |
|------|---------|
| api/app.py | Main API application |
| api/models.py | Pydantic models |
| src/chat.py | Chat logic |
| src/ingest.py | Ingestion logic |

---

## Add New Endpoint

### Step 1: Create Model

In api/models.py:

```python
from pydantic import BaseModel

class MyRequest(BaseModel):
    """Request model for my endpoint."""
    param1: str
    param2: int = 10

class MyResponse(BaseModel):
    """Response model for my endpoint."""
    result: str
    status: str
```

### Step 2: Add Endpoint

In api/app.py:

```python
from fastapi import APIRouter, HTTPException

router = APIRouter()

@router.post(
    "/my-endpoint",
    response_model=MyResponse,
    summary="My Endpoint",
    description="Description of what this endpoint does.",
    tags=["My Tags"]
)
async def my_endpoint(
    request: MyRequest,
    api_key: APIKeyModel = Depends(get_api_key)
) -> MyResponse:
    """
    My endpoint description.

    Args:
        request: My request parameters
        api_key: API authentication

    Returns:
        My response
    """
    # Your logic here
    result = process_data(request.param1, request.param2)

    return MyResponse(
        result=result,
        status="success"
    )

# Register router in app.py
app.include_router(router, prefix="/api/v1")
```

### Step 3: Add Validation

```python
from fastapi import Query

@router.get("/search")
async def search(
    query: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(10, ge=1, le=100)
):
    """Search endpoint with validation."""
    return {"query": query, "limit": limit}
```

---

## Testing

### Run Tests

```bash
# Run all tests
pytest tests/

# Run API tests
pytest tests/test_api.py

# Run with coverage
pytest --cov=api tests/
```

### Write Tests

In tests/test_api.py:

```python
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)

def test_my_endpoint():
    """Test my endpoint."""
    response = client.post(
        "/api/v1/my-endpoint",
        json={"param1": "test", "param2": 10},
        headers={"X-API-Key": "test-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

def test_validation():
    """Test request validation."""
    response = client.post(
        "/api/v1/my-endpoint",
        json={"param1": ""},  # Invalid
        headers={"X-API-Key": "test-key"}
    )

    assert response.status_code == 422  # Validation error
```

---

## Documentation

### Add Docstrings

```python
@router.post("/endpoint")
async def endpoint(request: Request):
    """
    Brief description.

    Detailed description of what this endpoint does.
    Include any important notes here.

    Args:
        request: Description of request

    Returns:
        Description of response

    Raises:
        HTTPException: When something goes wrong
    """
    pass
```

---

## Related Documents

- [API Examples](api-examples.md) - Integration examples
- [Testing](testing.md) - Testing guide
- [API Reference](api-reference.md) - Full API reference
