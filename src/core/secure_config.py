"""
Secure Configuration Loader for ALP

Provides secure configuration loading with:
- Environment variable validation
- Secret detection and warnings
- Production-ready defaults
"""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


# Patterns that indicate secrets (for detection)
SECRET_PATTERNS = [
    r"sk-[a-zA-Z0-9]{20,}",  # OpenAI-style keys
    r"sk-alp-[a-zA-Z0-9]{20,}",  # ALP-style keys
    r"eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*",  # JWT tokens
    r"ghp_[a-zA-Z0-9]{36}",  # GitHub tokens
    r"hf_[a-zA-Z0-9]{34,}",  # HuggingFace tokens
]

# Known insecure default values
INSECURE_DEFAULTS = [
    "sk-alp-prod-secure-default",
    "sk-alp-your-secure-key-here",
    "your-secret-key-here",
    "change-me",
    "password123",
    "admin",
    "default",
]


def _substitute_env_vars(config_obj: Any) -> Any:
    """
    Recursively substitute environment variables in configuration values.

    Supports ${VAR_NAME} and ${VAR_NAME:default} syntax.
    """
    if isinstance(config_obj, dict):
        return {key: _substitute_env_vars(value) for key, value in config_obj.items()}
    elif isinstance(config_obj, list):
        return [_substitute_env_vars(item) for item in config_obj]
    elif isinstance(config_obj, str):
        pattern = r"\$\{([^}:]+)(?::([^}]*))?\}"

        def replace_env_var(match: Any) -> str:
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""
            return os.environ.get(var_name, default_value)

        return re.sub(pattern, replace_env_var, config_obj)
    else:
        return config_obj


def _contains_secret(value: str) -> bool:
    """Check if a value contains a secret pattern."""
    for pattern in SECRET_PATTERNS:
        if re.search(pattern, value):
            return True
    return False


def _is_insecure_default(value: str) -> bool:
    """Check if value is a known insecure default."""
    return value in INSECURE_DEFAULTS


def _validate_api_key(api_key: str) -> bool:
    """
    Validate that API key is secure.

    Returns True if valid, False if insecure.
    """
    if not api_key:
        return False

    if _is_insecure_default(api_key):
        logger.warning(
            "INSECURE: API key is using default value. "
            "Please generate a secure API key."
        )
        return False

    if _contains_secret(api_key):
        # Check if it's a pattern or actual secret
        for pattern in INSECURE_DEFAULTS:
            if pattern in api_key.lower():
                logger.warning(
                    "INSECURE: API key may contain default value. "
                    "Please generate a new secure API key."
                )
                return False

    return True


def _scan_config_for_secrets(config: Dict[str, Any], path: str = "") -> List[str]:
    """
    Scan configuration for potential secrets.

    Returns list of warnings.
    """
    warnings: List[str] = []

    for key, value in config.items():
        current_path = f"{path}.{key}" if path else key

        if isinstance(value, dict):
            warnings.extend(_scan_config_for_secrets(value, current_path))
        elif isinstance(value, str):
            if (
                "key" in key.lower()
                or "secret" in key.lower()
                or "password" in key.lower()
            ):
                if _is_insecure_default(value):
                    warnings.append(
                        f"INSECURE DEFAULT: {current_path} uses known insecure default"
                    )
                elif _contains_secret(value):
                    warnings.append(f"POTENTIAL SECRET EXPOSED: {current_path}")

    return warnings


def load_secure_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration securely with validation.

    Performs:
    1. YAML loading with environment variable substitution
    2. Secret detection scanning
    3. API key validation
    4. Insecure default warnings

    Args:
        config_path: Path to configuration file

    Returns:
        Configuration dictionary

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is malformed
    """
    # Load configuration
    try:
        with open(config_path, encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Configuration file not found: {config_path}") from e
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error parsing configuration file: {e}") from e

    # Substitute environment variables
    config = _substitute_env_vars(config)

    # Check for environment override
    env = os.environ.get("ALP_ENVIRONMENT", "development")
    config.setdefault("environment", env)

    # Scan for secrets
    secret_warnings = _scan_config_for_secrets(config)
    for warning in secret_warnings:
        logger.warning(warning)

    # Validate API key
    api_config = config.get("api", {})
    api_key = api_config.get("api_key", "")

    if not _validate_api_key(api_key):
        logger.error(
            "CRITICAL: API key is not configured securely. "
            "Please set ALP_API_KEY environment variable or update config.yaml"
        )

    # Log security status
    if env == "production":
        logger.info("Running in PRODUCTION mode")
        if not _validate_api_key(api_key):
            logger.error(
                "PRODUCTION ERROR: Insecure API key detected. "
                "Refusing to start in production mode."
            )
            raise ValueError(
                "Insecure API key detected. Cannot start in production mode."
            )

    return config


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration with secure defaults.

    This is the recommended entry point for configuration loading.

    Args:
        config_path: Path to configuration file

    Returns:
        Configuration dictionary
    """
    return load_secure_config(config_path)
