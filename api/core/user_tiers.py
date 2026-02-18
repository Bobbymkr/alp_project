"""
ALP API Core - User Tiers
User tier system for rate limiting and access control.
"""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional


class UserTier(Enum):
    """User tier levels for rate limiting."""

    FREE = "free"
    PREMIUM = "premium"
    ADMIN = "admin"


@dataclass
class TierLimits:
    """Rate limits for a specific tier."""

    chat_limit: int
    batch_limit: int
    ingest_limit: int
    upload_limit: int
    backup_limit: int

    @property
    def is_unlimited(self) -> bool:
        """Check if this tier has unlimited access."""
        return self.chat_limit == -1


TIER_LIMITS: Dict[UserTier, TierLimits] = {
    UserTier.FREE: TierLimits(
        chat_limit=30,
        batch_limit=5,
        ingest_limit=3,
        upload_limit=5,
        backup_limit=1,
    ),
    UserTier.PREMIUM: TierLimits(
        chat_limit=100,
        batch_limit=20,
        ingest_limit=10,
        upload_limit=20,
        backup_limit=5,
    ),
    UserTier.ADMIN: TierLimits(
        chat_limit=-1,
        batch_limit=-1,
        ingest_limit=-1,
        upload_limit=-1,
        backup_limit=-1,
    ),
}

ENDPOINT_LIMIT_MAP = {
    "/chat": "chat_limit",
    "/chat/batch": "batch_limit",
    "/ingest": "ingest_limit",
    "/ingest_media": "ingest_limit",
    "/upload": "upload_limit",
    "/backup": "backup_limit",
}


def get_user_tier(api_key: Optional[str]) -> UserTier:
    """
    Determine user tier from API key.

    Checks environment variables for admin and premium key lists.

    Args:
        api_key: API key string (from X-API-Key header)

    Returns:
        UserTier enum value
    """
    if not api_key:
        return UserTier.FREE

    admin_keys = os.environ.get("ALP_ADMIN_API_KEYS", "")
    if admin_keys:
        admin_key_list = [k.strip() for k in admin_keys.split(",") if k.strip()]
        if api_key in admin_key_list:
            return UserTier.ADMIN

    premium_keys = os.environ.get("ALP_PREMIUM_API_KEYS", "")
    if premium_keys:
        premium_key_list = [k.strip() for k in premium_keys.split(",") if k.strip()]
        if api_key in premium_key_list:
            return UserTier.PREMIUM

    return UserTier.FREE


def get_tier_limits(tier: UserTier) -> TierLimits:
    """
    Get rate limits for a specific tier.

    Args:
        tier: UserTier enum value

    Returns:
        TierLimits dataclass with rate limits
    """
    return TIER_LIMITS.get(tier, TIER_LIMITS[UserTier.FREE])


def get_endpoint_limit(tier: UserTier, endpoint: str) -> int:
    """
    Get rate limit for a specific endpoint and tier.

    Args:
        tier: UserTier enum value
        endpoint: API endpoint path

    Returns:
        Rate limit for the endpoint (-1 for unlimited)
    """
    limits = get_tier_limits(tier)

    limit_attr = ENDPOINT_LIMIT_MAP.get(endpoint, "chat_limit")

    return getattr(limits, limit_attr, limits.chat_limit)


def is_unlimited(tier: UserTier) -> bool:
    """
    Check if a tier has unlimited access.

    Args:
        tier: UserTier enum value

    Returns:
        True if unlimited
    """
    return get_tier_limits(tier).is_unlimited


def get_tier_name(tier: UserTier) -> str:
    """
    Get string name of a tier.

    Args:
        tier: UserTier enum value

    Returns:
        Tier name string
    """
    return tier.value
