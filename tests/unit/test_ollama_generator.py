"""
Unit tests for the Ollama Generator and Factory.

Author: Taylor (QA Engineer)
Phase: 1 — Foundation Validation Gate
"""

import logging
import pytest
from unittest.mock import MagicMock, patch

from src.chat.generator import (
    OllamaGenerator,
    LegacyGenerator,
    create_generator,
)
from src.chat.ollama_client import OllamaClient, OllamaClientError


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def logger():
    return logging.getLogger("test_generator")


@pytest.fixture
def ollama_config():
    return {
        "llm": {
            "provider": "ollama",
            "model_name": "llama3:test"
        }
    }


@pytest.fixture
def legacy_config():
    return {
        "llm": {
            "provider": "legacy",
            "model_name": "microsoft/DialoGPT-medium"
        }
    }


@pytest.fixture
def empty_config():
    return {"llm": {}}


# ──────────────────────────────────────────────
# Factory Pattern Tests
# ──────────────────────────────────────────────

def test_create_generator_explicit_ollama(logger, ollama_config):
    """Test factory when 'ollama' is explicitly requested."""
    generator = create_generator(ollama_config, logger)
    assert isinstance(generator, OllamaGenerator)

def test_create_generator_explicit_legacy(logger, legacy_config):
    """Test factory when 'legacy' is explicitly requested."""
    generator = create_generator(legacy_config, logger)
    assert isinstance(generator, LegacyGenerator)

@patch("src.chat.generator.OLLAMA_AVAILABLE", False)
def test_create_generator_ollama_missing(logger, ollama_config):
    """Test factory fallback when ollama is requested but library is missing."""
    generator = create_generator(ollama_config, logger)
    assert isinstance(generator, LegacyGenerator)
    
@patch("src.chat.generator.OLLAMA_AVAILABLE", True)
@patch.object(OllamaGenerator, "initialize", return_value=True)
def test_create_generator_auto_detect_success(mock_init, logger, empty_config):
    """Test auto-detect prefers Ollama when available and connects."""
    generator = create_generator(empty_config, logger)
    assert isinstance(generator, OllamaGenerator)
    mock_init.assert_called_once()

@patch("src.chat.generator.OLLAMA_AVAILABLE", True)
@patch.object(OllamaGenerator, "initialize", return_value=False)
def test_create_generator_auto_detect_fail(mock_init, logger, empty_config):
    """Test auto-detect falls back to Legacy when Ollama connection fails."""
    generator = create_generator(empty_config, logger)
    assert isinstance(generator, LegacyGenerator)
    mock_init.assert_called_once()


# ──────────────────────────────────────────────
# OllamaGenerator Component Tests
# ──────────────────────────────────────────────

@patch.object(OllamaClient, "health_check", return_value=True)
@patch.object(OllamaClient, "is_model_available", return_value=True)
def test_ollama_generator_initialize_success(mock_is_avail, mock_hc, logger, ollama_config):
    """Test successful initialization of OllamaGenerator."""
    gen = OllamaGenerator(ollama_config, logger)
    
    assert gen.initialize() is True
    assert gen.is_initialized() is True
    assert gen.client is not None

@patch.object(OllamaClient, "health_check", return_value=False)
def test_ollama_generator_initialize_server_down(mock_hc, logger, ollama_config):
    """Test initialization fails when Ollama server is down."""
    gen = OllamaGenerator(ollama_config, logger)
    
    assert gen.initialize() is False
    assert gen.is_initialized() is False

@patch.object(OllamaClient, "health_check", return_value=True)
@patch.object(OllamaClient, "is_model_available", return_value=False)
def test_ollama_generator_initialize_model_missing(mock_is_avail, mock_hc, logger, ollama_config):
    """
    Test initialization succeeds but warns when model is missing.
    We don't fail because Ollama can pull models later.
    """
    gen = OllamaGenerator(ollama_config, logger)
    
    assert gen.initialize() is True
    assert gen.is_initialized() is True

def test_ollama_generator_generate_uninitialized(logger, ollama_config):
    """Test error message returned if not initialized."""
    gen = OllamaGenerator(ollama_config, logger)
    
    answer = gen.generate_answer("Prompt")
    assert "Error" in answer
    assert "not initialized" in answer

@patch.object(OllamaClient, "generate", return_value="Successful answer.")
def test_ollama_generator_generate_success(mock_gen, logger, ollama_config):
    """Test successful generation delegates correctly."""
    gen = OllamaGenerator(ollama_config, logger)
    gen._initialized = True
    gen.client = MagicMock()
    # Mock the client's generate method
    gen.client.generate = mock_gen
    
    answer = gen.generate_answer("Hello", system_prompt="Sys")
    
    assert answer == "Successful answer."
    mock_gen.assert_called_once_with(prompt="Hello", system_prompt="Sys")

@patch.object(OllamaClient, "generate", side_effect=OllamaClientError("Connection refused"))
def test_ollama_generator_generate_error(mock_gen, logger, ollama_config):
    """Test exception conversion to string message during generation."""
    gen = OllamaGenerator(ollama_config, logger)
    gen._initialized = True
    gen.client = MagicMock()
    gen.client.generate = mock_gen
    
    answer = gen.generate_answer("Hello")
    
    assert "Error:" in answer
    assert "Connection refused" in answer

# ──────────────────────────────────────────────
# Async Generator Tests
# ──────────────────────────────────────────────

@pytest.mark.asyncio
@patch.object(OllamaClient, "generate_async", return_value="Async answer.")
async def test_ollama_generator_generate_async_success(mock_gen, logger, ollama_config):
    """Test successful async generation delegates correctly."""
    gen = OllamaGenerator(ollama_config, logger)
    gen._initialized = True
    gen.client = AsyncMock()
    gen.client.generate_async = mock_gen
    
    answer = await gen.generate_answer_async("Async Hello")
    
    assert answer == "Async answer."
    mock_gen.assert_called_once()
