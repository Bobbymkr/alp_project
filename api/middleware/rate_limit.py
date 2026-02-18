"""
ALP API Middleware - Rate Limit Headers
Middleware to add rate limit headers to responses.
"""

from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add rate limit headers to all responses.

    Adds the following headers when rate limit info is available:
    - X-RateLimit-Limit: Maximum requests per window
    - X-RateLimit-Remaining: Remaining requests in current window
    - X-RateLimit-Reset: Unix timestamp when the window resets
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        if hasattr(request.state, "rate_limit_info"):
            info = request.state.rate_limit_info

            if info.get("limit", 0) > 0:
                response.headers["X-RateLimit-Limit"] = str(info["limit"])
                response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
                response.headers["X-RateLimit-Reset"] = str(info["reset"])

        if hasattr(request.state, "user_tier"):
            response.headers["X-User-Tier"] = request.state.user_tier

        return response


class RateLimitExceededMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle rate limit exceeded responses.

    Ensures consistent error response format when rate limited.
    """

    RATE_LIMITED_PATHS = [
        "/chat",
        "/chat/batch",
        "/ingest",
        "/ingest_media",
        "/upload",
        "/backup",
    ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "60")

            import json

            error_body = json.dumps(
                {
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit exceeded. Please retry after {retry_after} seconds.",
                        "details": {
                            "retry_after": int(retry_after),
                            "window": "minute",
                        },
                    }
                }
            )

            from fastapi.responses import JSONResponse

            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit exceeded. Please retry after {retry_after} seconds.",
                        "details": {
                            "retry_after": int(retry_after),
                            "window": "minute",
                        },
                    }
                },
                headers={
                    "Retry-After": retry_after,
                    "X-RateLimit-Limit": response.headers.get(
                        "X-RateLimit-Limit", "30"
                    ),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": response.headers.get("X-RateLimit-Reset", "0"),
                },
            )

        return response
