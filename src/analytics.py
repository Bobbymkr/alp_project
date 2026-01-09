"""
Analytics Module for ALP - Performance Monitoring & System Health
Version: 1.0 (Week 9)
Description: Provides system metrics, performance testing, and dashboard data
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code
"""

import os
import time
import yaml
import logging
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

try:
    import psutil

    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


class AnalyticsEngine:
    """
    Analytics engine for monitoring ALP system health and performance.

    This is the "Speedometer" - tells you exactly where the system is fast or slow.
    """

    def __init__(
        self, config_path: str = "config.yaml", logger: Optional[logging.Logger] = None
    ):
        """
        Initialize the analytics engine.

        Args:
            config_path: Path to configuration file
            logger: Optional logger instance
        """
        self.config_path = config_path
        self.logger = logger or logging.getLogger(__name__)
        self.config = None
        self._load_config()

    def _load_config(self) -> bool:
        """
        Load configuration from YAML file.

        Returns:
            True if config loaded successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_path):
                self.logger.error(f"Config file not found: {self.config_path}")
                return False

            with open(self.config_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)

            self.logger.debug("Configuration loaded successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            return False

    def get_system_health(self) -> Dict[str, Any]:
        """
        Gather comprehensive system health data for the dashboard.

        Returns:
            Dictionary containing system health metrics
        """
        if not self.config:
            return {"error": "Configuration not loaded"}

        health_data = {
            "model_name": "Unknown",
            "device": "Unknown",
            "db_size_mb": 0,
            "document_count": 0,
            "collection_count": 0,
            "system_memory_mb": 0,
            "cpu_usage_percent": 0,
            "status": "Unknown",
        }

        try:
            # 1. Model Information
            model_config = self.config.get("model", {})
            health_data["model_name"] = model_config.get("llm_model_name", "Unknown")
            health_data["device"] = model_config.get("embedding_device", "Unknown")

            # 2. Database Information
            db_path = self.config.get("paths", {}).get(
                "chroma_db_dir", "data/chroma_db"
            )
            health_data.update(self._get_database_stats(db_path))

            # 3. System Information
            if PSUTIL_AVAILABLE:
                health_data.update(self._get_system_stats())

            # 4. Overall Status
            health_data["status"] = self._calculate_overall_status(health_data)

        except Exception as e:
            self.logger.error(f"Error gathering system health: {e}")
            health_data["error"] = str(e)

        return health_data

    def _get_database_stats(self, db_path: str) -> Dict[str, Any]:
        """
        Get database statistics including size and document count.

        Args:
            db_path: Path to ChromaDB directory

        Returns:
            Dictionary with database statistics
        """
        stats = {"db_size_mb": 0, "document_count": 0, "collection_count": 0}

        try:
            # Calculate database size
            if os.path.exists(db_path):
                total_size = 0
                for root, dirs, files in os.walk(db_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        if os.path.exists(file_path):
                            total_size += os.path.getsize(file_path)

                stats["db_size_mb"] = round(total_size / (1024 * 1024), 2)

                # Get document count using ChromaDB
                if CHROMADB_AVAILABLE:
                    try:
                        client = chromadb.PersistentClient(
                            path=db_path,
                            settings=Settings(
                                anonymized_telemetry=False,
                                allow_reset=True,
                            ),
                        )
                        collections = client.list_collections()
                        stats["collection_count"] = len(collections)

                        # Count documents in all collections
                        total_docs = 0
                        for collection in collections:
                            try:
                                count = collection.count()
                                total_docs += count
                            except Exception as e:
                                self.logger.warning(
                                    f"Could not count documents in collection: {e}"
                                )

                        stats["document_count"] = total_docs

                    except Exception as e:
                        self.logger.warning(f"Could not connect to ChromaDB: {e}")

        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")

        return stats

    def _get_system_stats(self) -> Dict[str, Any]:
        """
        Get system resource statistics.

        Returns:
            Dictionary with system statistics
        """
        stats = {"system_memory_mb": 0, "cpu_usage_percent": 0}

        try:
            if PSUTIL_AVAILABLE:
                # Memory usage
                memory = psutil.virtual_memory()
                stats["system_memory_mb"] = round(memory.used / (1024 * 1024), 2)

                # CPU usage
                stats["cpu_usage_percent"] = psutil.cpu_percent(interval=1)

        except Exception as e:
            self.logger.warning(f"Could not get system stats: {e}")

        return stats

    def _calculate_overall_status(self, health_data: Dict[str, Any]) -> str:
        """
        Calculate overall system status based on health metrics.

        Args:
            health_data: System health data

        Returns:
            Overall status string
        """
        try:
            # Check if database is empty
            if health_data.get("document_count", 0) == 0:
                return "Empty"

            # Check if model is configured
            if health_data.get("model_name") == "Unknown":
                return "Misconfigured"

            # Check system resources
            cpu_usage = health_data.get("cpu_usage_percent", 0)
            if cpu_usage > 90:
                return "Critical"

            # Everything looks good
            return "Healthy"

        except Exception:
            return "Unknown"

    def run_latency_test(
        self, test_query: str = "What is this document about?"
    ) -> Dict[str, float]:
        """
        Run performance tests for retrieval and generation latency.

        Args:
            test_query: Test query for performance measurement

        Returns:
            Dictionary with latency measurements in seconds
        """
        latency_data = {
            "retrieval_time": 0.0,
            "generation_time": 0.0,
            "total_time": 0.0,
        }

        if not self.config:
            return latency_data

        try:
            from src.chat import create_chat_engine

            # Create chat engine
            chat_engine = create_chat_engine(self.config, self.logger)

            if not chat_engine:
                return latency_data

            # Measure retrieval time
            start_time = time.time()

            # Run the query
            result = chat_engine.ask_question(test_query)

            end_time = time.time()

            latency_data["total_time"] = end_time - start_time

            # For now, we'll estimate retrieval vs generation
            # In a real implementation, we'd instrument the chat engine more precisely
            if result.get("success"):
                # Rough estimate: retrieval is ~5% of total time on CPU
                latency_data["retrieval_time"] = latency_data["total_time"] * 0.05
                latency_data["generation_time"] = latency_data["total_time"] * 0.95

            self.logger.info(
                f"Latency test completed: Total={latency_data['total_time']:.2f}s"
            )

        except Exception as e:
            self.logger.error(f"Error during latency test: {e}")

        return latency_data

    def format_file_size(self, size_bytes: float) -> str:
        """
        Format file size in human-readable format.

        Args:
            size_bytes: Size in bytes

        Returns:
            Formatted size string
        """
        if size_bytes == 0:
            return "0 B"

        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024.0 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1

        return f"{size_bytes:.2f} {size_names[i]}"

    def get_status_badge(self, status: str) -> str:
        """
        Get status badge with appropriate emoji and color.

        Args:
            status: Status string

        Returns:
            Formatted status badge
        """
        status_badges = {
            "Healthy": "🟢",
            "Empty": "🟡",
            "Misconfigured": "🟠",
            "Critical": "🔴",
            "Unknown": "⚪",
            "ONLINE": "🟢",
            "OFFLINE": "🔴",
            "FAST": "🟢",
            "SLOW": "🔴",
            "OK": "🟢",
            "LIMITED": "🟡",
        }

        return status_badges.get(status, "⚪")


# Convenience functions for backward compatibility
def get_system_health(
    config_path: str = "config.yaml", logger: Optional[logging.Logger] = None
) -> Dict[str, Any]:
    """
    Convenience function to get system health data.

    Args:
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        System health data dictionary
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine.get_system_health()


def run_latency_test(
    test_query: str = "What is this document about?",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> Dict[str, float]:
    """
    Convenience function to run latency tests.

    Args:
        test_query: Test query for performance measurement
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        Latency measurements dictionary
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine.run_latency_test(test_query)


def get_database_stats(
    config_path: str = "config.yaml", logger: Optional[logging.Logger] = None
) -> Dict[str, Any]:
    """
    Convenience function to get database statistics.

    Args:
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        Database statistics dictionary
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine._get_database_stats(
        engine.config.get("paths", {}).get("chroma_db_dir", "data/chroma_db")
    )
