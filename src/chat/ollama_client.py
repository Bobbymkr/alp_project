"""
ALP Chat Module - Ollama Client
HTTP integration client for Ollama API (local LLM runner).

Provides:
- generate(): Instruction-following text generation
- chat(): Multi-turn conversation
- embed(): Batch embedding via Nomic Embed Text
- health_check(): Connection verification
- list_models(): Available model discovery
- Streaming support via async generators
- Auto-retry with exponential backoff

Author: Anika (Lead Backend Engineer)
Phase: 1 — Foundation
"""

import asyncio
import json
import logging
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from src.runtime_policy import require_local_url

try:
    import httpx

    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

logger = logging.getLogger(__name__)


class OllamaClientError(Exception):
    """Base exception for Ollama client errors."""
    pass


class OllamaConnectionError(OllamaClientError):
    """Raised when Ollama server is not reachable."""

    def __init__(self, base_url: str):
        self.base_url = base_url
        super().__init__(
            f"Cannot connect to Ollama at {base_url}. "
            f"Please ensure Ollama is running:\n"
            f"  1. Install: https://ollama.com/download\n"
            f"  2. Start:   ollama serve\n"
            f"  3. Verify:  curl {base_url}/api/tags"
        )


class OllamaModelNotFoundError(OllamaClientError):
    """Raised when the requested model is not available."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        super().__init__(
            f"Model '{model_name}' not found in Ollama. "
            f"Pull it with: ollama pull {model_name}"
        )


class OllamaTimeoutError(OllamaClientError):
    """Raised when Ollama request times out after all retries."""

    def __init__(self, model_name: str, timeout: int, retries: int):
        super().__init__(
            f"Ollama request timed out after {retries} retries "
            f"(timeout={timeout}s, model={model_name}). "
            f"Consider increasing timeout_seconds in config or using a smaller model."
        )


class OllamaOOMError(OllamaClientError):
    """Raised when Ollama runs out of memory."""

    def __init__(self, model_name: str):
        super().__init__(
            f"Out of memory loading model '{model_name}'. "
            f"Try a smaller model (e.g., phi3:mini) in config.yaml:\n"
            f"  llm:\n"
            f"    model_name: phi3:mini"
        )


class OllamaClient:
    """
    HTTP client for the Ollama API.

    Handles all communication with a local Ollama instance,
    providing text generation, chat, embeddings, and model management.

    Follows Principle #8 (Graceful Failure): every failure mode
    produces a clear, actionable error message.
    """

    # Retry configuration
    MAX_RETRIES = 3
    BACKOFF_BASE = 2  # seconds: 2, 4, 8

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model_name: str = "llama3:8b",
        embedding_model: str = "nomic-embed-text",
        temperature: float = 0.1,
        max_tokens: int = 2048,
        timeout_seconds: int = 120,
        system_prompt: Optional[str] = None,
        api_key: Optional[str] = None,
        local_only_mode: bool = True,
    ):
        """
        Initialize Ollama client.

        Args:
            base_url: Ollama server URL (default: localhost:11434)
            model_name: LLM model for generation (e.g., llama3:8b)
            embedding_model: Model for embeddings (e.g., nomic-embed-text)
            temperature: Generation temperature (0.0 = deterministic)
            max_tokens: Maximum tokens to generate
            timeout_seconds: Request timeout
            system_prompt: Default system prompt for all generations
        """
        if not HTTPX_AVAILABLE:
            raise ImportError(
                "httpx is required for OllamaClient. "
                "Install with: pip install httpx>=0.27.0"
            )

        self.base_url = base_url.rstrip("/")
        self.local_only_mode = local_only_mode
        require_local_url(
            {"privacy": {"local_only_mode": self.local_only_mode}},
            self.base_url,
            "Remote LLM endpoint",
        )
        self.model_name = model_name
        self.embedding_model = embedding_model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds
        self.system_prompt = system_prompt or (
            "You are a domain expert reasoning system. You analyze evidence, "
            "follow logical chains, and clearly distinguish between what you "
            "know from sources, what you infer, and what you don't know."
        )
        self.api_key = api_key

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

        logger.info(
            f"OllamaClient initialized: base_url={self.base_url}, "
            f"model={self.model_name}, embedding_model={self.embedding_model}, "
            f"authenticated={bool(self.api_key)}"
        )

    @property
    def sync_client(self) -> "httpx.Client":
        """Lazy-initialized synchronous HTTP client."""
        if self._sync_client is None or self._sync_client.is_closed:
            headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            self._sync_client = httpx.Client(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout_seconds, connect=10.0),
                headers=headers
            )
        return self._sync_client

    @property
    def async_client(self) -> "httpx.AsyncClient":
        """Lazy-initialized asynchronous HTTP client."""
        if self._async_client is None or self._async_client.is_closed:
            headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
            self._async_client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout_seconds, connect=10.0),
                headers=headers
            )
        return self._async_client

    def close(self):
        """Close HTTP clients and release resources."""
        if self._sync_client and not self._sync_client.is_closed:
            self._sync_client.close()
        if self._async_client and not self._async_client.is_closed:
            asyncio.get_event_loop().run_until_complete(self._async_client.aclose())

    # ──────────────────────────────────────────────
    # Health Check
    # ──────────────────────────────────────────────

    def health_check(self) -> bool:
        """
        Verify Ollama server is running and reachable.

        Returns:
            True if server is healthy, False otherwise.
        """
        try:
            response = self.sync_client.get("/api/tags")
            return response.status_code == 200
        except (httpx.ConnectError, httpx.ConnectTimeout):
            logger.warning(f"Ollama health check failed: cannot connect to {self.base_url}")
            return False
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    async def health_check_async(self) -> bool:
        """Async version of health_check."""
        try:
            response = await self.async_client.get("/api/tags")
            return response.status_code == 200
        except (httpx.ConnectError, httpx.ConnectTimeout):
            logger.warning(f"Ollama health check failed: cannot connect to {self.base_url}")
            return False
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    # ──────────────────────────────────────────────
    # Model Management
    # ──────────────────────────────────────────────

    def list_models(self) -> List[Dict[str, Any]]:
        """
        List all available models in Ollama.

        Returns:
            List of model info dicts with 'name', 'size', 'modified_at' keys.

        Raises:
            OllamaConnectionError: If server is not reachable.
        """
        try:
            response = self.sync_client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise OllamaConnectionError(self.base_url)
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            raise OllamaClientError(f"Failed to list models: {e}")

    def is_model_available(self, model_name: Optional[str] = None) -> bool:
        """
        Check if a specific model is pulled and available.

        Args:
            model_name: Model to check (defaults to self.model_name).

        Returns:
            True if the model is available.
        """
        target = model_name or self.model_name
        try:
            models = self.list_models()
            available_names = [m.get("name", "") for m in models]
            # Match with and without tag (llama3:8b matches llama3:8b,
            # llama3 matches llama3:latest)
            for name in available_names:
                if name == target or name.startswith(target + ":") or target.startswith(name.split(":")[0]):
                    return True
            return False
        except OllamaConnectionError:
            return False

    # ──────────────────────────────────────────────
    # Text Generation
    # ──────────────────────────────────────────────

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text using Ollama's /api/generate endpoint.

        Args:
            prompt: The user prompt / instruction.
            system_prompt: Override default system prompt.
            model: Override default model.
            temperature: Override default temperature.
            max_tokens: Override default max_tokens.

        Returns:
            Generated text string.

        Raises:
            OllamaConnectionError: If server is unreachable.
            OllamaModelNotFoundError: If model is not pulled.
            OllamaTimeoutError: If all retries exhausted.
            OllamaOOMError: If out of memory.
        """
        target_model = model or self.model_name
        payload = {
            "model": target_model,
            "prompt": prompt,
            "system": system_prompt or self.system_prompt,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
                "num_predict": max_tokens or self.max_tokens,
            },
        }

        response_data = self._request_with_retry(
            method="POST",
            endpoint="/api/generate",
            payload=payload,
            model_name=target_model,
        )

        return response_data.get("response", "")

    async def generate_async(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Async version of generate()."""
        target_model = model or self.model_name
        payload = {
            "model": target_model,
            "prompt": prompt,
            "system": system_prompt or self.system_prompt,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
                "num_predict": max_tokens or self.max_tokens,
            },
        }

        response_data = await self._request_with_retry_async(
            method="POST",
            endpoint="/api/generate",
            payload=payload,
            model_name=target_model,
        )

        return response_data.get("response", "")

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream generated tokens in real-time.

        Yields:
            Individual token strings as they are generated.
        """
        target_model = model or self.model_name
        payload = {
            "model": target_model,
            "prompt": prompt,
            "system": system_prompt or self.system_prompt,
            "stream": True,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
                "num_predict": max_tokens or self.max_tokens,
            },
        }

        try:
            async with self.async_client.stream(
                "POST", "/api/generate", json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            chunk = json.loads(line)
                            token = chunk.get("response", "")
                            if token:
                                yield token
                            if chunk.get("done", False):
                                return
                        except json.JSONDecodeError:
                            continue
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise OllamaConnectionError(self.base_url)

    # ──────────────────────────────────────────────
    # Chat (Multi-Turn)
    # ──────────────────────────────────────────────

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """
        Multi-turn chat using Ollama's /api/chat endpoint.

        Args:
            messages: List of {"role": "user"|"assistant"|"system", "content": "..."}
            model: Override default model.
            temperature: Override default temperature.

        Returns:
            Assistant's response text.
        """
        target_model = model or self.model_name
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
            },
        }

        response_data = self._request_with_retry(
            method="POST",
            endpoint="/api/chat",
            payload=payload,
            model_name=target_model,
        )

        message = response_data.get("message", {})
        return message.get("content", "")

    async def chat_async(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Async version of chat()."""
        target_model = model or self.model_name
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
            },
        }

        response_data = await self._request_with_retry_async(
            method="POST",
            endpoint="/api/chat",
            payload=payload,
            model_name=target_model,
        )

        message = response_data.get("message", {})
        return message.get("content", "")

    # ──────────────────────────────────────────────
    # Embeddings
    # ──────────────────────────────────────────────

    def embed(
        self,
        texts: List[str],
        model: Optional[str] = None,
    ) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts.

        Args:
            texts: List of text strings to embed.
            model: Override embedding model (defaults to nomic-embed-text).

        Returns:
            List of embedding vectors (list of floats).
        """
        target_model = model or self.embedding_model
        embeddings = []

        for text in texts:
            payload = {
                "model": target_model,
                "prompt": text,
            }

            response_data = self._request_with_retry(
                method="POST",
                endpoint="/api/embeddings",
                payload=payload,
                model_name=target_model,
            )

            embedding = response_data.get("embedding", [])
            embeddings.append(embedding)

        return embeddings

    async def embed_async(
        self,
        texts: List[str],
        model: Optional[str] = None,
    ) -> List[List[float]]:
        """Async version of embed()."""
        target_model = model or self.embedding_model
        embeddings = []

        for text in texts:
            payload = {
                "model": target_model,
                "prompt": text,
            }

            response_data = await self._request_with_retry_async(
                method="POST",
                endpoint="/api/embeddings",
                payload=payload,
                model_name=target_model,
            )

            embedding = response_data.get("embedding", [])
            embeddings.append(embedding)

        return embeddings

    # ──────────────────────────────────────────────
    # Internal: Retry Logic
    # ──────────────────────────────────────────────

    def _request_with_retry(
        self,
        method: str,
        endpoint: str,
        payload: Dict[str, Any],
        model_name: str,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request with exponential backoff retry.

        Retries on timeout and transient errors. Fails fast on
        connection errors and model-not-found errors.
        """
        last_exception = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"Ollama request attempt {attempt}/{self.MAX_RETRIES}: "
                    f"{method} {endpoint} (model={model_name})"
                )

                response = self.sync_client.request(
                    method=method,
                    url=endpoint,
                    json=payload,
                )

                # Check for model not found
                if response.status_code == 404:
                    raise OllamaModelNotFoundError(model_name)

                # Check for OOM or server error
                if response.status_code == 500:
                    error_text = response.text.lower()
                    if "out of memory" in error_text or "oom" in error_text:
                        raise OllamaOOMError(model_name)

                response.raise_for_status()
                return response.json()

            except (OllamaModelNotFoundError, OllamaOOMError):
                raise  # Don't retry these

            except (httpx.ConnectError, httpx.ConnectTimeout):
                raise OllamaConnectionError(self.base_url)

            except (httpx.ReadTimeout, httpx.WriteTimeout) as e:
                last_exception = e
                if attempt < self.MAX_RETRIES:
                    wait = self.BACKOFF_BASE ** attempt
                    logger.warning(
                        f"Ollama request timed out (attempt {attempt}/{self.MAX_RETRIES}). "
                        f"Retrying in {wait}s..."
                    )
                    time.sleep(wait)

            except httpx.HTTPStatusError as e:
                last_exception = e
                if attempt < self.MAX_RETRIES and e.response.status_code >= 500:
                    wait = self.BACKOFF_BASE ** attempt
                    logger.warning(
                        f"Ollama server error {e.response.status_code} "
                        f"(attempt {attempt}/{self.MAX_RETRIES}). Retrying in {wait}s..."
                    )
                    time.sleep(wait)
                else:
                    raise OllamaClientError(
                        f"Ollama request failed: {e.response.status_code} - {e.response.text}"
                    )

            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error in Ollama request: {e}")
                raise OllamaClientError(f"Unexpected error: {e}")

        raise OllamaTimeoutError(model_name, self.timeout_seconds, self.MAX_RETRIES)

    async def _request_with_retry_async(
        self,
        method: str,
        endpoint: str,
        payload: Dict[str, Any],
        model_name: str,
    ) -> Dict[str, Any]:
        """Async version of _request_with_retry."""
        last_exception = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"Ollama async request attempt {attempt}/{self.MAX_RETRIES}: "
                    f"{method} {endpoint} (model={model_name})"
                )

                response = await self.async_client.request(
                    method=method,
                    url=endpoint,
                    json=payload,
                )

                if response.status_code == 404:
                    raise OllamaModelNotFoundError(model_name)

                if response.status_code == 500:
                    error_text = response.text.lower()
                    if "out of memory" in error_text or "oom" in error_text:
                        raise OllamaOOMError(model_name)

                response.raise_for_status()
                return response.json()

            except (OllamaModelNotFoundError, OllamaOOMError):
                raise

            except (httpx.ConnectError, httpx.ConnectTimeout):
                raise OllamaConnectionError(self.base_url)

            except (httpx.ReadTimeout, httpx.WriteTimeout) as e:
                last_exception = e
                if attempt < self.MAX_RETRIES:
                    wait = self.BACKOFF_BASE ** attempt
                    logger.warning(
                        f"Ollama async request timed out (attempt {attempt}/{self.MAX_RETRIES}). "
                        f"Retrying in {wait}s..."
                    )
                    await asyncio.sleep(wait)

            except httpx.HTTPStatusError as e:
                last_exception = e
                if attempt < self.MAX_RETRIES and e.response.status_code >= 500:
                    wait = self.BACKOFF_BASE ** attempt
                    logger.warning(
                        f"Ollama server error {e.response.status_code} "
                        f"(attempt {attempt}/{self.MAX_RETRIES}). Retrying in {wait}s..."
                    )
                    await asyncio.sleep(wait)
                else:
                    raise OllamaClientError(
                        f"Ollama request failed: {e.response.status_code} - {e.response.text}"
                    )

            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error in Ollama async request: {e}")
                raise OllamaClientError(f"Unexpected error: {e}")

        raise OllamaTimeoutError(model_name, self.timeout_seconds, self.MAX_RETRIES)

    # ──────────────────────────────────────────────
    # Factory
    # ──────────────────────────────────────────────

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "OllamaClient":
        """
        Create an OllamaClient from ALP config dictionary.

        Args:
            config: The full ALP config dict (from config.yaml).

        Returns:
            Configured OllamaClient instance.
        """
        llm_config = config.get("llm", {})
        embedding_config = config.get("embeddings", {})

        # The llm config block contains model_name for generation, NOT the root model block.
        return cls(
            base_url=llm_config.get("base_url", "http://localhost:11434"),
            model_name=llm_config.get("model_name", "phi3:mini"),
            embedding_model=embedding_config.get("model_name", "nomic-embed-text"),
            temperature=llm_config.get("temperature", 0.1),
            max_tokens=llm_config.get("max_tokens", 2048),
            timeout_seconds=llm_config.get("timeout_seconds", 120),
            system_prompt=llm_config.get("system_prompt"),
            api_key=llm_config.get("api_key"),
            local_only_mode=config.get("privacy", {}).get("local_only_mode", True),
        )

    def __repr__(self) -> str:
        return (
            f"OllamaClient(base_url='{self.base_url}', "
            f"model='{self.model_name}', "
            f"embedding_model='{self.embedding_model}')"
        )
