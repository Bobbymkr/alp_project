"""
ALP API Core - Configuration
Configuration loading and initialization.
"""

import os
from typing import Any, Dict, Optional

from src.secure_keys import SecureKeyManager


def initialize_system(config_path: str = None) -> bool:
    """
    Initialize ALP system (load config, logger).

    Args:
        config_path: Path to configuration file

    Returns:
        True if initialization successful
    """
    if config_path is None:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        config_path = os.path.join(project_root, "config.yaml")

    try:
        from src.utils import load_config, setup_logging_advanced

        config = load_config(config_path)

        from api.core.state import app_state

        app_state.config = config
        app_state.logger = setup_logging_advanced(config)
        app_state.logger.info("ALP Web API starting...")

        model_name = config.get("model", {}).get("llm_model_name", "Unknown")
        device = config.get("model", {}).get("embedding_device", "cpu")
        app_state.logger.info(f"Model: {model_name}")
        app_state.logger.info(f"Device: {device}")

        app_state.chat_engine = None

        if SecureKeyManager.is_configured():
            app_state.logger.info(
                f"API authentication: ENABLED (key: {SecureKeyManager.get_key_hash()})"
            )
        else:
            env = os.environ.get("ALP_ENVIRONMENT", "development")
            if env == "production":
                app_state.logger.error(
                    "SECURITY ERROR: ALP_API_KEY not set in production mode. "
                    "API requests will be rejected."
                )
            else:
                app_state.logger.warning(
                    "API authentication: NOT CONFIGURED - All requests will be accepted (development mode)"
                )

        return True

    except Exception as e:
        print(f"Failed to initialize system: {e}")
        import traceback

        traceback.print_exc()
        return False
