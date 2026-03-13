"""
Base Discovery Client

Abstract base class for all discovery clients with common functionality:
- Rate limiting
- Error handling
- Logging
- Retry logic
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class DiscoveryError(Exception):
    """Base exception for discovery errors."""

    pass


class RateLimitError(DiscoveryError):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str, retry_after: Optional[float] = None):
        super().__init__(message)
        self.retry_after = retry_after


class NetworkError(DiscoveryError):
    """Raised when network request fails."""

    pass


@dataclass
class DiscoveredResource:
    """Generic discovered resource with common fields."""

    id: str
    source_type: str
    title: str
    url: str
    author_or_channel: str
    relevance_score: float = 0.0
    discovered_at: datetime = None
    from_approved_source: bool = False
    approved_source_id: Optional[str] = None
    published_date: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None

    def __post_init__(self):
        if self.discovered_at is None:
            self.discovered_at = datetime.now()


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, requests_per_second: float = 3.0):
        self.rate = requests_per_second
        self.tokens = requests_per_second
        self.last_update = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquire permission to make a request."""
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.tokens = min(self.rate, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens < 1.0:
                wait_time = (1.0 - self.tokens) / self.rate
                logger.debug(f"Rate limit: waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self.tokens = 0.0
            else:
                self.tokens -= 1.0


class DiscoveryClientBase(ABC):
    """
    Abstract base class for discovery clients.

    Provides:
    - Rate limiting
    - Retry logic
    - Error handling
    - Logging
    """

    def __init__(
        self,
        rate_limit: float = 3.0,
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        """
        Initialize the discovery client.

        Args:
            rate_limit: Maximum requests per second
            max_retries: Maximum retry attempts for failed requests
            timeout: Request timeout in seconds
        """
        self.rate_limiter = RateLimiter(requests_per_second=rate_limit)
        self.max_retries = max_retries
        self.timeout = timeout
        self._session: Optional[Any] = None

    @property
    @abstractmethod
    def source_type(self) -> str:
        """Return the source type identifier."""
        pass

    async def _request_with_retry(self, coro_fn) -> Any:
        """
        Execute request with retry logic.

        Args:
            coro_fn: Callable that returns a coroutine

        Returns:
            Result of the coroutine

        Raises:
            RateLimitError: If rate limit is exceeded
            NetworkError: If request fails after retries
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                await self.rate_limiter.acquire()
                result = await coro_fn()
                return result
            except RateLimitError as e:
                logger.warning(f"Rate limit hit: {e}")
                if e.retry_after:
                    await asyncio.sleep(e.retry_after)
                last_error = e
            except asyncio.TimeoutError as e:
                logger.warning(f"Timeout (attempt {attempt + 1}/{self.max_retries})")
                last_error = NetworkError(f"Request timeout: {e}")
            except Exception as e:
                logger.warning(
                    f"Request failed (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                last_error = NetworkError(str(e))

                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2**attempt)  # Exponential backoff

        raise last_error or NetworkError("Request failed")

    async def close(self) -> None:
        """Close any open connections."""
        if self._session:
            await self._session.close()
            self._session = None

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
