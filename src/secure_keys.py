"""
ALP Secure Key Management Module
Version: 1.0 (Week 1 - Security Hardening)
Description: Secure API key management for ALP system

This module provides:
- Secure API key validation via environment variables
- Constant-time comparison to prevent timing attacks
- Key generation utilities for initial setup

SECURITY PRINCIPLES:
1. API keys MUST be set via ALP_API_KEY environment variable
2. No hardcoded fallback keys - system fails closed if not configured
3. Constant-time comparison prevents timing attacks
4. Clear error messages guide users to proper configuration

Usage:
    # Set environment variable
    export ALP_API_KEY=sk-alp-your-secure-key

    # Validate incoming key
    from src.secure_keys import SecureKeyManager
    if SecureKeyManager.validate_key(provided_key):
        # Proceed with request
        pass
"""

import logging
import os
import secrets
from typing import Optional

logger = logging.getLogger("ALP.SecureKeys")


class SecureKeyManager:
    """
    Secure API key management for ALP system.

    This class provides secure methods for:
    - Retrieving API keys from environment variables
    - Validating provided keys against stored keys
    - Generating new secure keys for initial setup

    SECURITY: All key comparisons use secrets.compare_digest() for
    constant-time comparison, preventing timing attacks.
    """

    ENV_VAR_NAME = "ALP_API_KEY"
    KEY_PREFIX = "sk-alp-"

    @classmethod
    def get_api_key(cls) -> Optional[str]:
        """
        Retrieve the API key from environment variable.

        Returns:
            The API key if set, None otherwise

        Note:
            In development mode (ALP_ENVIRONMENT=development), a warning
            is logged if the key is not set. In production, this is an error.
        """
        api_key = os.environ.get(cls.ENV_VAR_NAME)

        if not api_key:
            env = os.environ.get("ALP_ENVIRONMENT", "development")
            if env == "production":
                logger.critical(
                    f"SECURITY ERROR: {cls.ENV_VAR_NAME} environment variable not set. "
                    "API authentication will fail. "
                    "Generate a key: python -c \"import secrets; print('sk-alp-' + secrets.token_urlsafe(32))\""
                )
            else:
                logger.warning(
                    f"{cls.ENV_VAR_NAME} environment variable not set. "
                    "API authentication will be disabled in development mode."
                )
            return None

        return api_key

    @classmethod
    def validate_key(cls, provided_key: Optional[str]) -> bool:
        """
        Validate a provided API key against the configured key.

        Uses constant-time comparison to prevent timing attacks.

        Args:
            provided_key: The key provided in the request

        Returns:
            True if the key is valid, False otherwise

        Security:
            - Returns False immediately if provided_key is None or empty
            - Returns False if no API key is configured
            - Uses secrets.compare_digest() for constant-time comparison
        """
        if not provided_key:
            logger.debug("API key validation failed: no key provided")
            return False

        expected_key = cls.get_api_key()

        if not expected_key:
            logger.warning(
                "API key validation failed: no key configured in environment"
            )
            return False

        # Use constant-time comparison to prevent timing attacks
        is_valid = secrets.compare_digest(provided_key, expected_key)

        if is_valid:
            logger.debug("API key validation successful")
        else:
            logger.warning("API key validation failed: invalid key")

        return is_valid

    @classmethod
    def generate_key(cls) -> str:
        """
        Generate a new secure API key.

        Returns:
            A new secure API key with the format: sk-alp-<random-token>

        Usage:
            Run this to generate a key for initial setup:

            python -c "from src.secure_keys import SecureKeyManager; print(SecureKeyManager.generate_key())"
        """
        random_token = secrets.token_urlsafe(32)
        return f"{cls.KEY_PREFIX}{random_token}"

    @classmethod
    def is_configured(cls) -> bool:
        """
        Check if an API key is properly configured.

        Returns:
            True if API key is set in environment, False otherwise
        """
        return cls.get_api_key() is not None

    @classmethod
    def get_key_hash(cls) -> Optional[str]:
        """
        Get a safe hash of the API key for logging purposes.

        Returns:
            A masked version of the key (e.g., "sk-alp-abc...xyz") or None
        """
        api_key = cls.get_api_key()
        if not api_key:
            return None

        if len(api_key) <= 12:
            return "***"

        return f"{api_key[:8]}...{api_key[-4:]}"


def get_api_key() -> Optional[str]:
    """
    Convenience function to get the API key.

    Returns:
        The API key if configured, None otherwise
    """
    return SecureKeyManager.get_api_key()


def validate_api_key(provided_key: Optional[str]) -> bool:
    """
    Convenience function to validate an API key.

    Args:
        provided_key: The key to validate

    Returns:
        True if valid, False otherwise
    """
    return SecureKeyManager.validate_key(provided_key)


def generate_api_key() -> str:
    """
    Convenience function to generate a new API key.

    Returns:
        A new secure API key
    """
    return SecureKeyManager.generate_key()


if __name__ == "__main__":
    print("ALP Secure Key Manager")
    print("=" * 50)
    print()
    print("Generate a new API key:")
    print(f"  {SecureKeyManager.generate_key()}")
    print()
    print("Set it in your environment:")
    print(f"  export {SecureKeyManager.ENV_VAR_NAME}=<your-key>")
    print()
    print("Or add to .env file:")
    print(f"  {SecureKeyManager.ENV_VAR_NAME}=<your-key>")
    print()
    print("Current status:")
    if SecureKeyManager.is_configured():
        print(f"  API Key: {SecureKeyManager.get_key_hash()} (configured)")
    else:
        print("  API Key: NOT CONFIGURED")
