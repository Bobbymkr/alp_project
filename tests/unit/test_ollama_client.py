"""
Unit tests for the Ollama HTTP Client.

Author: Taylor (QA Engineer)
Phase: 1 — Foundation Validation Gate
"""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from src.chat.ollama_client import (
    OllamaClient,
    OllamaClientError,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    OllamaTimeoutError,
    OllamaOOMError,
)

# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def base_url():
    return "http://localhost:11434"

@pytest.fixture
def client(base_url):
    """Provides a fresh OllamaClient for each test."""
    # Fast timeouts for testing
    cli = OllamaClient(
        base_url=base_url,
        model_name="llama3:test",
        timeout_seconds=1,
    )
    # Don't sleep during retries in tests
    cli.BACKOFF_BASE = 0.01 
    yield cli
    cli.close()

# ──────────────────────────────────────────────
# Health Check Tests
# ──────────────────────────────────────────────

@patch("src.chat.ollama_client.httpx.Client.get")
def test_health_check_success(mock_get, client):
    """Test health check when server is up."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_get.return_value = mock_response

    assert client.health_check() is True
    mock_get.assert_called_once_with("/api/tags")

@patch("src.chat.ollama_client.httpx.Client.get")
def test_health_check_connection_error(mock_get, client):
    """Test health check when server is down."""
    mock_get.side_effect = httpx.ConnectError("Connection refused")
    
    assert client.health_check() is False

# ──────────────────────────────────────────────
# Model Availability Tests
# ──────────────────────────────────────────────

@patch("src.chat.ollama_client.httpx.Client.get")
def test_list_models_success(mock_get, client):
    """Test parsing of model list."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "models": [
            {"name": "llama3:test"},
            {"name": "phi3:mini"}
        ]
    }
    mock_get.return_value = mock_response

    models = client.list_models()
    assert len(models) == 2
    assert models[0]["name"] == "llama3:test"

@patch("src.chat.ollama_client.httpx.Client.get")
def test_is_model_available(mock_get, client):
    """Test specific model availability check."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "models": [{"name": "llama3:test"}]
    }
    mock_get.return_value = mock_response

    assert client.is_model_available("llama3:test") is True
    assert client.is_model_available("llama3") is True # Should match prefix
    assert client.is_model_available("unknown:model") is False

# ──────────────────────────────────────────────
# Text Generation & Retry Tests
# ──────────────────────────────────────────────

@patch("src.chat.ollama_client.httpx.Client.request")
def test_generate_success(mock_request, client):
    """Test successful text generation."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {"response": "This is a test answer."}
    mock_request.return_value = mock_response

    answer = client.generate(prompt="Hello")
    assert answer == "This is a test answer."
    
    # Verify the payload structure
    call_args = mock_request.call_args[1]
    assert call_args["method"] == "POST"
    assert call_args["url"] == "/api/generate"
    assert call_args["json"]["prompt"] == "Hello"
    assert call_args["json"]["model"] == "llama3:test"
    assert call_args["json"]["stream"] is False

@patch("src.chat.ollama_client.httpx.Client.request")
def test_generate_model_not_found(mock_request, client):
    """Test immediate failure when model is missing (no retries)."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 404
    mock_request.return_value = mock_response

    with pytest.raises(OllamaModelNotFoundError):
        client.generate("Hello")
        
    assert mock_request.call_count == 1 # Shouldn't retry on 404

@patch("src.chat.ollama_client.httpx.Client.request")
def test_generate_retry_on_timeout(mock_request, client):
    """Test exponential backoff retries on timeout."""
    # Fail twice with timeout, succeed on third try
    success_response = MagicMock(spec=httpx.Response)
    success_response.status_code = 200
    success_response.json.return_value = {"response": "Finally"}
    
    mock_request.side_effect = [
        httpx.ReadTimeout("Timeout 1"),
        httpx.ReadTimeout("Timeout 2"),
        success_response
    ]

    answer = client.generate("Hello")
    assert answer == "Finally"
    assert mock_request.call_count == 3

@patch("src.chat.ollama_client.httpx.Client.request")
def test_generate_exhaust_retries(mock_request, client):
    """Test timeout error raised after all retries fail."""
    mock_request.side_effect = httpx.ReadTimeout("Timeout")

    with pytest.raises(OllamaTimeoutError):
        client.generate("Hello")
        
    assert mock_request.call_count == client.MAX_RETRIES

@patch("src.chat.ollama_client.httpx.Client.request")
def test_generate_oom_error(mock_request, client):
    """Test specific OOM error detection."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 500
    mock_response.text = "CUDA out of memory in llama.cpp"
    mock_request.return_value = mock_response

    with pytest.raises(OllamaOOMError):
        client.generate("Hello")

# ──────────────────────────────────────────────
# Async Generation Tests
# ──────────────────────────────────────────────

@pytest.mark.asyncio
@patch("src.chat.ollama_client.httpx.AsyncClient.request")
async def test_generate_async_success(mock_request, client):
    """Test successful async generation."""
    mock_response = AsyncMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {"response": "Async answer."}
    
    # We must patch the context manager behavior of httpx response if needed, 
    # but for simple requests, returning a mock is enough
    mock_request.return_value = mock_response

    answer = await client.generate_async("Hello")
    assert answer == "Async answer."

# ──────────────────────────────────────────────
# Factory Pattern Tests
# ──────────────────────────────────────────────

def test_client_from_config():
    """Test creation from full ALP config."""
    config = {
        "llm": {
            "base_url": "http://test:11434",
            "model_name": "custom:model",
            "temperature": 0.5,
            "max_tokens": 100,
            "timeout_seconds": 60,
        },
        "embeddings": {
            "model_name": "custom-embed"
        }
    }
    
    cli = OllamaClient.from_config(config)
    
    assert cli.base_url == "http://test:11434"
    assert cli.model_name == "custom:model"
    assert cli.temperature == 0.5
    assert cli.max_tokens == 100
    assert cli.timeout_seconds == 60
    assert cli.embedding_model == "custom-embed"
