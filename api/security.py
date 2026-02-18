"""
ALP API Security Module
Version: 1.0 (Production Hardening)
Description: Security middleware for production deployment

This module provides:
- IP whitelisting
- Request logging
- Security headers
- Production mode enforcement
"""

import os
import time
import json
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from pathlib import Path

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class IPWhitelistMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce IP whitelisting in production mode.

    In production mode, only requests from whitelisted IPs are allowed.
    In development mode, all IPs are allowed.
    """

    def __init__(self, app, config: Optional[Dict[str, Any]] = None):
        super().__init__(app)
        self.config = config or {}
        api_config = self.config.get("api", {})

        self.production_mode = api_config.get("production_mode", False)
        self.allowed_ips = set(api_config.get("allowed_ips", []))

    async def dispatch(self, request: Request, call_next: Callable) -> Any:
        """Process request with IP whitelist check."""
        # Skip IP check in development mode
        if not self.production_mode:
            return await call_next(request)

        # Skip IP check for health endpoint
        if request.url.path == "/health":
            return await call_next(request)

        # Get client IP
        client_ip = self._get_client_ip(request)

        # Check whitelist
        if self.allowed_ips and client_ip not in self.allowed_ips:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: IP {client_ip} is not authorized",
            )

        # Store IP in request state for logging
        request.state.client_ip = client_ip

        return await call_next(request)

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request, handling proxies."""
        # Check X-Forwarded-For header (common with proxies)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()

        # Check X-Real-IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # Fall back to direct connection
        if request.client:
            return request.client.host

        return "unknown"


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all API requests.

    Logs:
    - Timestamp
    - Client IP
    - Method and path
    - User agent
    - Response status
    - Processing time
    - API key (hashed for security)
    """

    def __init__(self, app, config: Optional[Dict[str, Any]] = None):
        super().__init__(app)
        self.config = config or {}
        api_config = self.config.get("api", {})

        logging_config = api_config.get("request_logging", {})
        self.enabled = logging_config.get("enabled", True)
        self.log_file = logging_config.get("log_file", "logs/api_access.log")
        self.log_auth_failures = logging_config.get("log_auth_failures", True)
        self.log_sensitive_data = logging_config.get("log_sensitive_data", False)

        # Ensure log directory exists
        log_path = Path(self.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # Track request counts for rate limiting monitoring
        self.request_counts: Dict[str, List[float]] = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Any:
        """Process request with logging."""
        if not self.enabled:
            return await call_next(request)

        start_time = time.time()

        # Collect request info
        client_ip = getattr(request.state, "client_ip", None)
        if not client_ip:
            client_ip = self._get_client_ip(request)

        user_agent = request.headers.get("User-Agent", "unknown")
        api_key = request.headers.get("X-API-Key", "")

        # Hash the API key for logging (security)
        if api_key and not self.log_sensitive_data:
            api_key_hash = (
                f"{api_key[:8]}...{api_key[-4:]}" if len(api_key) > 12 else "***"
            )
        else:
            api_key_hash = api_key if self.log_sensitive_data else ""

        # Process request
        try:
            response = await call_next(request)
            status_code = response.status_code
        except HTTPException as e:
            status_code = e.status_code
            # Log auth failures separately if configured
            if self.log_auth_failures and status_code in (401, 403):
                self._log_auth_failure(
                    request, client_ip, user_agent, api_key_hash, e.detail
                )
            raise
        except Exception as e:
            status_code = 500
            raise
        finally:
            # Calculate processing time
            processing_time = time.time() - start_time

            # Log the request
            self._log_request(
                timestamp=datetime.now().isoformat(),
                client_ip=client_ip,
                method=request.method,
                path=request.url.path,
                user_agent=user_agent,
                api_key_hash=api_key_hash,
                status_code=status_code,
                processing_time=processing_time,
            )

        return response

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        if request.client:
            return request.client.host

        return "unknown"

    def _log_request(self, **kwargs):
        """Write request log entry."""
        try:
            with open(self.log_file, "a") as f:
                log_entry = json.dumps(kwargs)
                f.write(log_entry + "\n")
        except Exception as e:
            # Fail silently to avoid breaking the API
            pass

    def _log_auth_failure(
        self,
        request: Request,
        client_ip: str,
        user_agent: str,
        api_key_hash: str,
        detail: str,
    ):
        """Log authentication failure for security monitoring."""
        try:
            failure_log = self.log_file.replace(".log", "_failures.log")
            with open(failure_log, "a") as f:
                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "event": "auth_failure",
                    "client_ip": client_ip,
                    "method": request.method,
                    "path": request.url.path,
                    "user_agent": user_agent,
                    "api_key_hash": api_key_hash,
                    "reason": detail,
                }
                f.write(json.dumps(entry) + "\n")
        except Exception:
            pass


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.

    Adds:
    - Strict-Transport-Security (HSTS)
    - X-Frame-Options
    - X-Content-Type-Options
    - Content-Security-Policy
    - X-XSS-Protection
    - Referrer-Policy
    """

    def __init__(self, app, config: Optional[Dict[str, Any]] = None):
        super().__init__(app)
        self.config = config or {}
        api_config = self.config.get("api", {})

        headers_config = api_config.get("security_headers", {})
        self.enabled = headers_config.get("enabled", True)
        self.hsts_max_age = headers_config.get("hsts_max_age", 31536000)
        self.csp = headers_config.get("content_security_policy", "default-src 'self'")

    async def dispatch(self, request: Request, call_next: Callable) -> Any:
        """Add security headers to response."""
        response = await call_next(request)

        if not self.enabled:
            return response

        # Add security headers
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        response.headers["Content-Security-Policy"] = self.csp

        # HSTS (only in production with HTTPS)
        api_config = self.config.get("api", {})
        if api_config.get("production_mode", False) and api_config.get(
            "require_https", False
        ):
            response.headers["Strict-Transport-Security"] = (
                f"max-age={self.hsts_max_age}; includeSubDomains"
            )

        return response


class ProductionAuthEnforcer:
    """
    Helper class to enforce mandatory authentication in production mode.

    This is used by the API key validation dependency in app.py.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        api_config = self.config.get("api", {})

        self.production_mode = api_config.get("production_mode", False)
        self.api_key = api_config.get("api_key", "")

    def validate_api_key(self, provided_key: Optional[str]) -> bool:
        """
        Validate API key based on environment mode.

        In production: Key MUST be valid
        In development: Empty key allowed if not configured
        """
        # In production, key is mandatory
        if self.production_mode:
            if not provided_key:
                return False
            if not self.api_key:
                # Production without API key configured is an error
                return False
            return provided_key == self.api_key

        # In development, allow empty key if not configured
        if not self.api_key:
            return True

        return provided_key == self.api_key


class RateLimitMonitor:
    """
    In-memory rate limit monitor with user tier support.

    Tracks requests by API key (user identity) for authenticated APIs.
    Supports multiple tiers: free, premium, admin (unlimited).

    Note: For production with multiple instances, use Redis or similar.
    This is suitable for single-instance deployments.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        api_config = self.config.get("api", {})

        rate_config = api_config.get("rate_limiting", {})
        self.enabled = rate_config.get("enabled", True)
        self.window_seconds = rate_config.get("window_seconds", 60)

        self.default_limit = self._parse_limit(
            rate_config.get("default_limit", "100/minute")
        )
        self.endpoint_limits = {
            "/chat": self._parse_limit(rate_config.get("chat_limit", "30/minute")),
            "/ingest": self._parse_limit(rate_config.get("ingest_limit", "5/minute")),
            "/upload": self._parse_limit(rate_config.get("upload_limit", "10/minute")),
            "/backup": self._parse_limit(rate_config.get("backup_limit", "3/minute")),
        }

        self.tier_limits = self._load_tier_limits(rate_config)

        self.requests: Dict[str, Dict[str, List[float]]] = {}

    def _parse_limit(self, limit_str: str) -> tuple:
        """Parse limit string like '30/minute' into (count, seconds)."""
        parts = limit_str.split("/")
        count = int(parts[0])

        time_unit = parts[1] if len(parts) > 1 else "minute"
        time_map = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
        seconds = time_map.get(time_unit, 60)

        return (count, seconds)

    def _load_tier_limits(self, rate_config: dict) -> Dict[str, Dict[str, int]]:
        """Load tier-specific rate limits from config."""
        return {
            "free": {
                "/chat": rate_config.get("free_chat_limit", 30),
                "/chat/batch": rate_config.get("free_batch_limit", 5),
                "/ingest": rate_config.get("free_ingest_limit", 3),
                "/ingest_media": rate_config.get("free_ingest_limit", 3),
                "/upload": rate_config.get("free_upload_limit", 5),
                "/backup": rate_config.get("free_backup_limit", 1),
            },
            "premium": {
                "/chat": rate_config.get("premium_chat_limit", 100),
                "/chat/batch": rate_config.get("premium_batch_limit", 20),
                "/ingest": rate_config.get("premium_ingest_limit", 10),
                "/ingest_media": rate_config.get("premium_ingest_limit", 10),
                "/upload": rate_config.get("premium_upload_limit", 20),
                "/backup": rate_config.get("premium_backup_limit", 5),
            },
            "admin": {
                "/chat": -1,
                "/chat/batch": -1,
                "/ingest": -1,
                "/ingest_media": -1,
                "/upload": -1,
                "/backup": -1,
            },
        }

    def is_allowed(
        self,
        user_id: str,
        endpoint: str,
        tier: str = "free",
    ) -> tuple:
        """
        Check if request is allowed under rate limit.

        Args:
            user_id: User identifier (API key or client IP)
            endpoint: API endpoint path
            tier: User tier (free, premium, admin)

        Returns:
            Tuple of (allowed: bool, retry_after: Optional[int], headers: dict)
        """
        if not self.enabled:
            return (True, None, {})

        tier_limits = self.tier_limits.get(tier, self.tier_limits["free"])
        limit = tier_limits.get(endpoint, tier_limits.get("/chat", 30))

        if limit == -1:
            return (True, None, {"limit": -1, "remaining": -1, "reset": 0})

        now = time.time()
        cutoff = now - self.window_seconds

        if user_id not in self.requests:
            self.requests[user_id] = {}
        if endpoint not in self.requests[user_id]:
            self.requests[user_id][endpoint] = []

        self.requests[user_id][endpoint] = [
            t for t in self.requests[user_id][endpoint] if t > cutoff
        ]

        current_count = len(self.requests[user_id][endpoint])
        remaining = max(0, limit - current_count)
        reset_time = int(now + self.window_seconds)

        if current_count >= limit:
            oldest = min(self.requests[user_id][endpoint])
            retry_after = int(oldest + self.window_seconds - now) + 1
            return (
                False,
                retry_after,
                {"limit": limit, "remaining": 0, "reset": reset_time},
            )

        self.requests[user_id][endpoint].append(now)

        return (
            True,
            None,
            {"limit": limit, "remaining": remaining - 1, "reset": reset_time},
        )

    def is_allowed_legacy(self, client_ip: str, endpoint: str) -> tuple:
        """
        Legacy method for backward compatibility.

        Args:
            client_ip: Client IP address
            endpoint: API endpoint path

        Returns:
            Tuple of (allowed: bool, retry_after: Optional[int])
        """
        allowed, retry_after, _ = self.is_allowed(client_ip, endpoint, "free")
        return (allowed, retry_after)

    def get_remaining(self, user_id: str, endpoint: str, tier: str = "free") -> int:
        """Get remaining requests for user/endpoint."""
        tier_limits = self.tier_limits.get(tier, self.tier_limits["free"])
        limit = tier_limits.get(endpoint, tier_limits.get("/chat", 30))

        if limit == -1:
            return -1

        if user_id in self.requests and endpoint in self.requests[user_id]:
            now = time.time()
            cutoff = now - self.window_seconds
            recent = [t for t in self.requests[user_id][endpoint] if t > cutoff]
            return max(0, limit - len(recent))

        return limit

    def get_user_usage(self, user_id: str) -> Dict[str, int]:
        """
        Get current usage for a user across all endpoints.

        Args:
            user_id: User identifier

        Returns:
            Dictionary mapping endpoints to request counts
        """
        now = time.time()
        cutoff = now - self.window_seconds

        usage = {}
        if user_id in self.requests:
            for endpoint, timestamps in self.requests[user_id].items():
                recent = [t for t in timestamps if t > cutoff]
                usage[endpoint] = len(recent)

        return usage

    def reset_user(self, user_id: str) -> None:
        """
        Reset rate limit tracking for a user.

        Args:
            user_id: User identifier
        """
        if user_id in self.requests:
            del self.requests[user_id]


# Convenience functions for use in app.py
def create_security_middleware(app, config: Dict[str, Any]):
    """Create and configure all security middleware."""
    from starlette.middleware.cors import CORSMiddleware

    # Add IP whitelist middleware
    app.add_middleware(IPWhitelistMiddleware, config=config)

    # Add request logging middleware
    app.add_middleware(RequestLoggingMiddleware, config=config)

    # Add security headers middleware
    app.add_middleware(SecurityHeadersMiddleware, config=config)

    return app


def check_production_auth(provided_key: Optional[str], config: Dict[str, Any]) -> bool:
    """Check if API key is valid for production environment."""
    enforcer = ProductionAuthEnforcer(config)
    return enforcer.validate_api_key(provided_key)
