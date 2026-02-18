"""
ALP API Core Package
Core utilities for API including state, config, dependencies, and user tiers.
"""

from api.core.state import AppState, app_state
from api.core.config import initialize_system
from api.core.dependencies import (
    get_api_key,
    get_chat_engine,
    get_config,
    get_logger,
    get_user_tier,
    check_rate_limit,
)
from api.core.user_tiers import (
    UserTier,
    TierLimits,
    get_user_tier as determine_user_tier,
    get_tier_limits,
    get_endpoint_limit,
    is_unlimited,
    TIER_LIMITS,
)

__all__ = [
    "AppState",
    "app_state",
    "initialize_system",
    "get_api_key",
    "get_chat_engine",
    "get_config",
    "get_logger",
    "get_user_tier",
    "check_rate_limit",
    "UserTier",
    "TierLimits",
    "determine_user_tier",
    "get_tier_limits",
    "get_endpoint_limit",
    "is_unlimited",
    "TIER_LIMITS",
]
