"""
Configuration Handler Module for ALP

Provides configuration loading and saving functionality
with environment variable substitution support.
"""

import os
import re
from typing import Any, Dict

import yaml


def _substitute_env_vars(config_obj: Any) -> Any:
    """
    Recursively substitute environment variables in configuration values.

    Supports ${VAR_NAME} and ${VAR_NAME:default} syntax.

    Args:
        config_obj: Configuration object (dict, list, or primitive)

    Returns:
        Configuration object with environment variables substituted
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


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file with environment variable substitution.

    Args:
        config_path: Path to the configuration file

    Returns:
        Dictionary containing configuration settings with env vars substituted

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is malformed
    """
    try:
        with open(config_path, encoding="utf-8") as file:
            config = yaml.safe_load(file)

        config = _substitute_env_vars(config)

        return config
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Configuration file not found: {config_path}") from e
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error parsing configuration file: {e}") from e


def save_config(config: Dict[str, Any], config_path: str = "config.yaml") -> None:
    """
    Save configuration to YAML file with atomic write.

    Args:
        config: Configuration dictionary to save
        config_path: Path to configuration file

    Raises:
        OSError: If file cannot be written
        yaml.YAMLError: If config cannot be serialized
    """
    try:
        temp_path = config_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            yaml.safe_dump(config, file, default_flow_style=False, sort_keys=False)

        os.replace(temp_path, config_path)

    except OSError as e:
        raise OSError(f"Failed to write configuration file: {e}") from e
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Error serializing configuration: {e}") from e
