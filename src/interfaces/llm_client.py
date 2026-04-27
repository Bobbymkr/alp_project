"""
LLM Client Interface.

Defines the contract for LLM (Large Language Model) client implementations.
Enables swapping between Ollama, OpenAI, Anthropic, and other providers.

Example:
    >>> class MyLLMClient(ABCLLMClient):
    ...     def generate(self, prompt: str) -> LLMResponse:
    ...         pass  # Implementation here
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for LLM client.

    Attributes:
        model: Model name (e.g., 'llama3', 'gpt-4').
        temperature: Sampling temperature (0.0 to 2.0).
        max_tokens: Maximum tokens to generate.
        timeout: Request timeout in seconds.
        base_url: Base URL for API endpoint (if applicable).
        api_key: API key for authentication (if applicable).
    """

    model: str
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: float = 30.0
    base_url: str | None = None
    api_key: str | None = None


@dataclass(frozen=True)
class LLMResponse:
    """Response from an LLM request.

    Attributes:
        text: Generated text response.
        model: Model that generated the response.
        usage: Token usage information (input, output, total).
        finish_reason: Why generation stopped (stop, length, error).
        latency_ms: Time taken to generate response in milliseconds.
    """

    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str | None = None
    latency_ms: float = 0.0


class LLMError(Exception):
    """Base exception for LLM-related errors.

    Subclasses:
        LLMConnectionError: Failed to connect to LLM service.
        LLMTimeoutError: Request timed out.
        LLMModelNotFoundError: Requested model not available.
        LLMRateLimitError: Rate limit exceeded.
        LLMOutOfMemoryError: Model ran out of memory.
    """

    pass


class LLMConnectionError(LLMError):
    """Raised when connection to LLM service fails."""

    pass


class LLMTimeoutError(LLMError):
    """Raised when LLM request times out."""

    pass


class LLMModelNotFoundError(LLMError):
    """Raised when the requested model is not available."""

    pass


class LLMRateLimitError(LLMError):
    """Raised when rate limit is exceeded."""

    pass


class LLMOutOfMemoryError(LLMError):
    """Raised when the model runs out of memory."""

    pass


class ABCLLMClient(ABC):
    """Abstract base class for LLM clients.

    This interface defines the contract that all LLM client
    implementations must follow. It enables:

    - Swapping between Ollama, OpenAI, Anthropic backends
    - Testing with mock implementations
    - Unified error handling across providers

    All methods are synchronous by default. Implementations should
    override with async variants if async support is needed.
    """

    @abstractmethod
    def generate(
        self,
        prompt: str,
        config: LLMConfig | None = None,
        system_prompt: str | None = None,
    ) -> LLMResponse:
        """Generate a text response from a prompt.

        Args:
            prompt: Input prompt for the LLM.
            config: Optional configuration override. If None, uses defaults.
            system_prompt: Optional system prompt override for providers that support it.

        Returns:
            LLMResponse containing generated text and metadata.

        Raises:
            LLMError: On any LLM-related failure.
        """
        ...

    @abstractmethod
    def generate_stream(
        self,
        prompt: str,
        config: LLMConfig | None = None,
        system_prompt: str | None = None,
    ) -> Iterator[str]:
        """Generate a streaming text response.

        Args:
            prompt: Input prompt for the LLM.
            config: Optional configuration override.
            system_prompt: Optional system prompt override for providers that support it.

        Yields:
            Text chunks as they are generated.

        Raises:
            LLMError: On any LLM-related failure.
        """
        ...

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Generate embeddings for text.

        Args:
            text: Input text to embed.

        Returns:
            List of embedding values.

        Raises:
            LLMError: On any LLM-related failure.
        """
        ...

    @abstractmethod
    def list_models(self) -> list[str]:
        """List available models.

        Returns:
            List of available model names.

        Raises:
            LLMError: On any LLM-related failure.
        """
        ...

    @abstractmethod
    def is_model_available(self, model: str) -> bool:
        """Check if a specific model is available.

        Args:
            model: Model name to check.

        Returns:
            True if model is available, False otherwise.
        """
        ...

    @abstractmethod
    def get_config(self) -> LLMConfig:
        """Get current client configuration.

        Returns:
            LLMConfig with current settings.
        """
        ...
