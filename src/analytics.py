"""
Analytics Module for ALP - Performance Monitoring & System Health.

This module now acts as the compatibility facade for the split analytics
subsystem. Health/status concerns live in ``src.analytics_health`` and
latency/tuning concerns live in ``src.analytics_tuning``.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Optional

import yaml

from src.analytics_health import (
    calculate_overall_status,
    format_file_size,
    get_auto_pilot_status,
    get_clara_stats,
    get_database_stats as collect_database_stats,
    get_status_badge,
    get_system_stats,
)
from src.analytics_tuning import (
    detect_vulnerabilities,
    get_tuning_config as collect_tuning_config,
    log_tuning_result as append_tuning_result,
    run_latency_test as execute_latency_test,
    run_precise_latency_test as execute_precise_latency_test,
)


class AnalyticsEngine:
    """
    Analytics engine for monitoring ALP system health and performance.

    This remains the stable entry point for the rest of the codebase while the
    implementation is split into single-responsibility modules.
    """

    def __init__(
        self,
        config_path: str = "config.yaml",
        logger: Optional[logging.Logger] = None,
    ):
        self.config_path = config_path
        self.logger = logger or logging.getLogger(__name__)
        self.config: dict[str, Any] | None = None
        self._load_config()

    def _load_config(self) -> bool:
        """Load configuration from YAML file."""
        try:
            if not os.path.exists(self.config_path):
                self.logger.error(f"Config file not found: {self.config_path}")
                return False

            with open(self.config_path, encoding="utf-8") as handle:
                self.config = yaml.safe_load(handle)

            self.logger.debug("Configuration loaded successfully")
            return True
        except Exception as exc:
            self.logger.error(f"Failed to load config: {exc}")
            return False

    def get_system_health(self) -> dict[str, Any]:
        """Gather comprehensive system health data for the dashboard."""
        if not self.config:
            return {"error": "Configuration not loaded"}

        health_data: dict[str, Any] = {
            "model_name": "Unknown",
            "device": "Unknown",
            "db_size_mb": 0,
            "document_count": 0,
            "collection_count": 0,
            "system_memory_mb": 0,
            "cpu_usage_percent": 0,
            "status": "Unknown",
            "clara_enabled": False,
            "context_length_tokens": 0,
            "deep_collection_count": 0,
            "compression_ratio": 0.0,
            "retrieval_mode": "standard",
        }

        try:
            model_config = self.config.get("model", {})
            health_data["model_name"] = model_config.get("llm_model_name", "Unknown")
            health_data["device"] = model_config.get("embedding_device", "Unknown")

            clara_config = self.config.get("clara", {})
            health_data["clara_enabled"] = clara_config.get("enabled", False)
            health_data["compression_threshold"] = clara_config.get(
                "compression_threshold",
                4096,
            )
            health_data["max_context_length"] = clara_config.get(
                "max_context_length",
                10000,
            )

            db_path = self.config.get("paths", {}).get("chroma_db_dir", "data/chroma_db")
            health_data.update(self._get_database_stats(db_path))

            if health_data["clara_enabled"]:
                health_data.update(self._get_clara_stats(db_path))

            health_data.update(self._get_system_stats())
            health_data.update(self._get_auto_pilot_status())
            health_data["status"] = self._calculate_overall_status(health_data)
        except Exception as exc:
            self.logger.error(f"Error gathering system health: {exc}")
            health_data["error"] = str(exc)

        return health_data

    def _get_database_stats(self, db_path: str) -> dict[str, Any]:
        """Get database statistics including size and document count."""
        return collect_database_stats(db_path, self.logger)

    def _get_clara_stats(self, db_path: str) -> dict[str, Any]:
        """Get CLARA-specific statistics from both collections."""
        return get_clara_stats(self.config or {}, db_path, self.logger)

    def _get_system_stats(self) -> dict[str, Any]:
        """Get system resource statistics."""
        return get_system_stats(self.logger)

    def _calculate_overall_status(self, health_data: dict[str, Any]) -> str:
        """Calculate the overall dashboard status string."""
        return calculate_overall_status(health_data)

    def _get_auto_pilot_status(self) -> dict[str, Any]:
        """Get auto-pilot metrics for dashboard display."""
        return get_auto_pilot_status(self.config or {}, self.logger)

    def run_latency_test(
        self,
        test_query: str = "What is this document about?",
    ) -> dict[str, float | int | bool]:
        """Run performance tests for retrieval and generation latency."""
        return execute_latency_test(self.config, self.logger, test_query)

    def run_precise_latency_test(
        self,
        test_query: str = "What is this document about?",
    ) -> dict[str, Any]:
        """Run a comprehensive latency test with detailed breakdown."""
        return execute_precise_latency_test(self.config, self.logger, test_query)

    def _detect_vulnerabilities(self, test_result: dict[str, Any]) -> list[str]:
        """Detect performance vulnerabilities based on benchmark results."""
        return detect_vulnerabilities(test_result)

    def get_tuning_config(self) -> dict[str, Any]:
        """Get current tuning-related configuration values."""
        return collect_tuning_config(self.config)

    def log_tuning_result(
        self,
        test_type: str,
        param_name: str,
        param_value: Any,
        latency: dict[str, float],
        quality: str,
        notes: str = "",
    ) -> bool:
        """Log a tuning test result to the tuning results file."""
        return append_tuning_result(
            self.config,
            self.logger,
            test_type,
            param_name,
            param_value,
            latency,
            quality,
            notes,
        )

    def format_file_size(self, size_bytes: float) -> str:
        """Format file size in human-readable form."""
        return format_file_size(size_bytes)

    def get_status_badge(self, status: str) -> str:
        """Get the dashboard badge glyph for a status value."""
        return get_status_badge(status)


def get_system_health(
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> dict[str, Any]:
    """Convenience function to get system health data."""
    engine = AnalyticsEngine(config_path, logger)
    return engine.get_system_health()


def run_latency_test(
    test_query: str = "What is this document about?",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> dict[str, float | int | bool]:
    """Convenience function to run latency tests."""
    engine = AnalyticsEngine(config_path, logger)
    return engine.run_latency_test(test_query)


def get_database_stats(
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> dict[str, Any]:
    """Convenience function to get database statistics."""
    engine = AnalyticsEngine(config_path, logger)
    return engine._get_database_stats(
        (engine.config or {}).get("paths", {}).get("chroma_db_dir", "data/chroma_db")
    )


def run_precise_latency_test(
    test_query: str = "What is this document about?",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> dict[str, Any]:
    """Convenience function to run precise latency tests."""
    engine = AnalyticsEngine(config_path, logger)
    return engine.run_precise_latency_test(test_query)


def get_tuning_config(
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> dict[str, Any]:
    """Convenience function to get tuning configuration."""
    engine = AnalyticsEngine(config_path, logger)
    return engine.get_tuning_config()


def log_tuning_result(
    test_type: str,
    param_name: str,
    param_value: Any,
    latency: dict[str, float],
    quality: str,
    notes: str = "",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> bool:
    """Convenience function to log tuning results."""
    engine = AnalyticsEngine(config_path, logger)
    return engine.log_tuning_result(
        test_type,
        param_name,
        param_value,
        latency,
        quality,
        notes,
    )
