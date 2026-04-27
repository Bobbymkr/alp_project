"""
Runtime policy helpers for ALP mission enforcement.

These helpers make privacy-sensitive rules explicit and reusable instead of
leaving them as informal conventions spread across call sites.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse


class LocalOnlyPolicyError(PermissionError):
    """Raised when an operation violates ALP's local-only privacy policy."""


def is_local_only_mode(config: dict[str, Any] | None) -> bool:
    """Return whether ALP should enforce local-only behavior."""
    if not config:
        return True
    privacy = config.get("privacy", {})
    return bool(privacy.get("local_only_mode", True))


def is_loopback_url(url: str) -> bool:
    """Return True when a URL points to the local machine."""
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    return hostname in {"localhost", "127.0.0.1", "::1", "0.0.0.0"}


def require_local_url(
    config: dict[str, Any] | None,
    url: str,
    capability: str,
) -> None:
    """Require a URL to remain on the local machine when local-only is enabled."""
    if not is_local_only_mode(config):
        return
    if is_loopback_url(url):
        return
    raise LocalOnlyPolicyError(
        f"{capability} is blocked in local-only mode. "
        f"Expected a localhost/loopback URL, got: {url}"
    )


def require_network_opt_in(
    config: dict[str, Any] | None,
    capability: str,
) -> None:
    """Block outbound network-dependent features unless local-only is disabled."""
    if is_local_only_mode(config):
        raise LocalOnlyPolicyError(
            f"{capability} is disabled while privacy.local_only_mode is enabled."
        )
