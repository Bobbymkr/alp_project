"""
ALP API Core - State Management
Application state singleton for managing dependencies.
"""

from logging import Logger
from typing import Any, Dict, Optional


class AppState:
    """
    Application state for managing dependencies.

    Singleton pattern for global application state.
    Stores config, logger, and chat engine references.
    """

    _instance: Optional["AppState"] = None

    def __new__(cls) -> "AppState":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.config = None
            cls._instance.logger = None
            cls._instance.chat_engine = None
        return cls._instance

    def __init__(self):
        self.config: Optional[Dict[str, Any]] = None
        self.logger: Optional[Logger] = None
        self.chat_engine: Optional[Any] = None

    def reset(self) -> None:
        """Reset state for testing."""
        self.config = None
        self.logger = None
        self.chat_engine = None


app_state = AppState()
