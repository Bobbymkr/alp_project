"""
ALP API Core - Dependencies
FastAPI dependency injection functions.
"""

import os
from typing import Dict, Optional, Tuple

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader

from api.models.common import APIKeyModel
from api.core.state import app_state


API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def get_api_key(
    api_key_header_value: Optional[str] = Depends(api_key_header),
) -> APIKeyModel:
    """
    Validate API key for authentication.

    Uses SecureKeyManager for secure key validation with:
    - Environment variable-based key storage (ALP_API_KEY)
    - Constant-time comparison to prevent timing attacks
    - Proper error handling and logging

    Args:
        api_key_header_value: API key from request header

    Returns:
        API key model if valid

    Raises:
        HTTPException: If API key is missing or invalid
    """
    from src.secure_keys import SecureKeyManager

    if not SecureKeyManager.is_configured():
        env = os.environ.get("ALP_ENVIRONMENT", "development")
        if env == "production":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="API key not configured. Set ALP_API_KEY environment variable.",
            )
        return APIKeyModel(api_key=api_key_header_value or "")

    if api_key_header_value is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key missing. Include X-API-Key header in your request.",
        )

    if not SecureKeyManager.validate_key(api_key_header_value):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )

    return APIKeyModel(api_key=api_key_header_value)


def get_user_tier(api_key: APIKeyModel = Depends(get_api_key)) -> str:
    """
    Get user tier from API key.

    Args:
        api_key: Validated API key model

    Returns:
        User tier string (free, premium, admin)
    """
    from api.core.user_tiers import get_user_tier as _get_user_tier

    return _get_user_tier(api_key.api_key).value


def check_rate_limit(
    request: Request,
    endpoint: str,
    api_key: APIKeyModel = Depends(get_api_key),
) -> Tuple[bool, Dict]:
    """
    Check rate limit for the current request.

    Args:
        request: FastAPI request object
        endpoint: API endpoint path
        api_key: Validated API key model

    Returns:
        Tuple of (is_allowed, rate_limit_headers)

    Raises:
        HTTPException: If rate limit exceeded
    """
    from api.core.user_tiers import get_user_tier, get_tier_name, is_unlimited
    from api.security import RateLimitMonitor

    user_tier = get_user_tier(api_key.api_key)
    tier_name = get_tier_name(user_tier)

    if is_unlimited(user_tier):
        request.state.rate_limit_info = {"limit": -1, "remaining": -1, "reset": 0}
        request.state.user_tier = tier_name
        return True, {}

    monitor = getattr(app_state, "rate_limit_monitor", None)
    if monitor is None:
        monitor = RateLimitMonitor(app_state.config)
        app_state.rate_limit_monitor = monitor

    user_id = api_key.api_key or request.client.host if request.client else "unknown"

    allowed, retry_after, headers = monitor.is_allowed(
        user_id=user_id,
        endpoint=endpoint,
        tier=tier_name,
    )

    request.state.rate_limit_info = headers
    request.state.user_tier = tier_name

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    return allowed, headers


def get_chat_engine():
    """
    Get or create chat engine instance.

    Returns:
        Chat engine instance

    Raises:
        HTTPException: If chat engine cannot be initialized
    """
    from api.core.state import app_state

    needs_reinit = False

    if app_state.chat_engine is None:
        needs_reinit = True
    else:
        # Check if ChromaDB is connected
        engine = app_state.chat_engine
        if hasattr(engine, "retriever"):
            retriever = engine.retriever
            if retriever and not getattr(retriever, "collection", None):
                needs_reinit = True
                app_state.logger.info(
                    "Chat engine needs reinitialization (ChromaDB not connected)"
                )

    if needs_reinit:
        try:
            from src.chat import create_chat_engine

            app_state.chat_engine = create_chat_engine(
                app_state.config, app_state.logger
            )
            app_state.logger.info("Chat engine initialized")
        except Exception as e:
            app_state.logger.error(f"Failed to initialize chat engine: {e}")
            raise HTTPException(
                status_code=500, detail="Failed to initialize chat engine"
            ) from e

    return app_state.chat_engine


def get_config() -> Dict:
    """
    Get application configuration.

    Returns:
        Configuration dictionary

    Raises:
        HTTPException: If system not initialized
    """
    from api.core.state import app_state

    if app_state.config is None:
        raise HTTPException(status_code=500, detail="System not initialized")

    return app_state.config


def get_logger():
    """
    Get application logger.

    Returns:
        Logger instance or None
    """
    from api.core.state import app_state

    return app_state.logger
