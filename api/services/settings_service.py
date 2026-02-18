"""
ALP API Services - Settings Service
Settings management helpers.
"""

from datetime import datetime
from typing import Any, Dict, Optional

from api.core.state import app_state

SETTINGS_SCHEMA = {
    "model": {
        "model_name": {"type": str, "required": True},
        "temperature": {"type": float, "min": 0.0, "max": 1.0, "required": True},
        "max_tokens": {"type": int, "min": 1, "max": 4096, "required": True},
        "embedding_model": {"type": str, "required": True},
        "embedding_device": {
            "type": str,
            "enum": ["cuda", "cpu", "auto"],
            "required": True,
        },
    },
    "rag": {
        "top_k": {"type": int, "min": 1, "max": 20, "required": True},
        "similarity_threshold": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "required": True,
        },
        "citations_enabled": {"type": bool, "required": True},
        "anti_hallucination": {"type": bool, "required": True},
    },
    "text_processing": {
        "chunk_size": {"type": int, "min": 100, "max": 2000, "required": True},
        "chunk_overlap": {"type": int, "min": 0, "max": 500, "required": True},
        "separators": {"type": list, "required": True},
    },
    "features": {
        "vision_enabled": {"type": bool, "required": True},
        "audio_enabled": {"type": bool, "required": True},
        "auto_pilot": {"type": bool, "required": True},
        "hierarchical_retrieval": {"type": bool, "required": True},
    },
    "ui": {
        "theme": {
            "type": str,
            "enum": ["auto", "morning", "afternoon", "evening", "night"],
            "required": True,
        },
        "font_size": {
            "type": str,
            "enum": ["small", "medium", "large"],
            "required": True,
        },
        "sidebar_collapsed": {"type": bool, "required": True},
    },
    "security": {
        "max_login_attempts": {"type": int, "min": 1, "max": 10, "required": True},
        "lockout_duration_seconds": {
            "type": int,
            "min": 60,
            "max": 3600,
            "required": True,
        },
        "backup_encryption_enabled": {"type": bool, "required": True},
    },
}

_settings_cache: Dict[str, Any] = {}
_settings_last_updated: Optional[str] = None


def validate_setting_value(key: str, value: Any, category: str) -> tuple[bool, str]:
    """Validate a setting value against the schema."""
    if category not in SETTINGS_SCHEMA:
        return True, ""

    category_schema = SETTINGS_SCHEMA[category]
    if key not in category_schema:
        return True, ""

    field_schema = category_schema[key]

    if not isinstance(value, field_schema["type"]):
        return (
            False,
            f"Expected {field_schema['type'].__name__}, got {type(value).__name__}",
        )

    if isinstance(value, (int, float)):
        if "min" in field_schema and value < field_schema["min"]:
            return False, f"Value {value} is below minimum {field_schema['min']}"
        if "max" in field_schema and value > field_schema["max"]:
            return False, f"Value {value} is above maximum {field_schema['max']}"

    if "enum" in field_schema and value not in field_schema["enum"]:
        return False, f"Value must be one of {field_schema['enum']}"

    return True, ""


def load_settings() -> Dict[str, Any]:
    """Load settings from config file and cache."""
    global _settings_cache, _settings_last_updated

    if app_state.config:
        settings = {
            "model": {
                "model_name": app_state.config.get("llm", {}).get(
                    "model_name", "llama3"
                ),
                "temperature": app_state.config.get("llm", {}).get("temperature", 0.1),
                "max_tokens": app_state.config.get("llm", {}).get("max_tokens", 512),
                "embedding_model": app_state.config.get("embeddings", {}).get(
                    "model_name", "all-MiniLM-L6-v2"
                ),
                "embedding_device": app_state.config.get("embeddings", {}).get(
                    "device", "cpu"
                ),
            },
            "rag": {
                "top_k": app_state.config.get("rag", {}).get("top_k", 5),
                "similarity_threshold": app_state.config.get("rag", {}).get(
                    "similarity_threshold", 0.7
                ),
                "citations_enabled": app_state.config.get("rag", {}).get(
                    "citations_enabled", True
                ),
                "anti_hallucination": app_state.config.get("rag", {}).get(
                    "anti_hallucination", True
                ),
            },
            "text_processing": {
                "chunk_size": app_state.config.get("text_processing", {}).get(
                    "chunk_size", 512
                ),
                "chunk_overlap": app_state.config.get("text_processing", {}).get(
                    "chunk_overlap", 50
                ),
                "separators": app_state.config.get("text_processing", {}).get(
                    "separators", ["\n\n", "\n", " ", ""]
                ),
            },
            "features": {
                "vision_enabled": app_state.config.get("features", {}).get(
                    "vision_enabled", False
                ),
                "audio_enabled": app_state.config.get("features", {}).get(
                    "audio_enabled", False
                ),
                "auto_pilot": app_state.config.get("features", {}).get(
                    "auto_pilot", True
                ),
                "hierarchical_retrieval": app_state.config.get("features", {}).get(
                    "hierarchical_retrieval", False
                ),
            },
            "ui": {"theme": "auto", "font_size": "medium", "sidebar_collapsed": False},
            "security": {
                "max_login_attempts": app_state.config.get("security", {}).get(
                    "max_login_attempts", 3
                ),
                "lockout_duration_seconds": app_state.config.get("security", {}).get(
                    "lockout_duration_seconds", 300
                ),
                "backup_encryption_enabled": app_state.config.get("security", {}).get(
                    "backup_encryption_enabled", True
                ),
            },
        }
        _settings_cache = settings
        _settings_last_updated = datetime.now().isoformat()
        return settings

    return _settings_cache


def save_settings(settings: Dict[str, Any]) -> bool:
    """Save settings back to config file."""
    global _settings_cache, _settings_last_updated

    try:
        if app_state.config:
            if "model" in settings:
                if "llm" not in app_state.config:
                    app_state.config["llm"] = {}
                app_state.config["llm"].update(settings["model"])

            if "rag" in settings:
                if "rag" not in app_state.config:
                    app_state.config["rag"] = {}
                app_state.config["rag"].update(settings["rag"])

            _settings_cache = settings
            _settings_last_updated = datetime.now().isoformat()

            return True
    except Exception as e:
        if app_state.logger:
            app_state.logger.error(f"Error saving settings: {e}")

    return False


def get_last_updated() -> Optional[str]:
    """Get the last updated timestamp."""
    return _settings_last_updated
