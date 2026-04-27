"""
Health and status helpers for the analytics subsystem.

This keeps dashboard-oriented concerns separate from latency/tuning logic while
preserving the public API exposed by ``src.analytics``.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any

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


def get_database_stats(
    db_path: str,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Collect size and document counts for the ChromaDB store."""
    stats: dict[str, Any] = {
        "db_size_mb": 0,
        "document_count": 0,
        "collection_count": 0,
    }

    try:
        if not os.path.exists(db_path):
            return stats

        total_size = 0
        for root, _dirs, files in os.walk(db_path):
            for file_name in files:
                file_path = os.path.join(root, file_name)
                if os.path.exists(file_path):
                    total_size += os.path.getsize(file_path)

        stats["db_size_mb"] = round(total_size / (1024 * 1024), 2)

        if not CHROMADB_AVAILABLE:
            return stats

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

            total_docs = 0
            for collection in collections:
                try:
                    total_docs += collection.count()
                except Exception as exc:
                    logger.warning(
                        f"Could not count documents in collection: {exc}"
                    )
            stats["document_count"] = total_docs
        except Exception as exc:
            logger.warning(f"Could not connect to ChromaDB for stats: {exc}")
            stats["db_connection_error"] = str(exc)
    except Exception as exc:
        logger.error(f"Error getting database stats: {exc}")
        stats["error"] = str(exc)

    return stats


def get_clara_stats(
    config: dict[str, Any],
    db_path: str,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Collect CLARA-specific collection and compression metrics."""
    clara_stats: dict[str, Any] = {
        "deep_collection_count": 0,
        "context_length_tokens": 0,
        "compression_ratio": 0.0,
        "retrieval_mode": "standard",
    }

    if not CHROMADB_AVAILABLE:
        clara_stats["error"] = "ChromaDB not available for CLARA stats"
        return clara_stats

    try:
        client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
        clara_config = config.get("clara", {})
        deep_collection_name = clara_config.get(
            "deep_collection_name",
            "alp_deep_knowledge_base",
        )

        try:
            deep_collection = client.get_collection(name=deep_collection_name)
            clara_stats["deep_collection_count"] = deep_collection.count()
        except Exception:
            clara_stats["deep_collection_count"] = 0

        try:
            standard_collection = client.get_collection(name="alp_knowledge_base")
            standard_count = standard_collection.count()
        except Exception:
            standard_count = 0

        estimated_tokens_per_chunk = 125
        clara_stats["context_length_tokens"] = standard_count * estimated_tokens_per_chunk

        if clara_stats["deep_collection_count"] > 0 and standard_count > 0:
            clara_stats["compression_ratio"] = (
                clara_stats["deep_collection_count"] / standard_count
            )

        clara_threshold = clara_config.get("compression_threshold", 4096)
        clara_stats["retrieval_mode"] = (
            "clara"
            if clara_stats["context_length_tokens"] > clara_threshold
            else "standard"
        )
    except Exception as exc:
        logger.warning(f"Error getting CLARA stats (ChromaDB connection issue): {exc}")
        clara_stats["error"] = "ChromaDB connection failed"
        clara_stats["retrieval_mode"] = "unknown"

    return clara_stats


def get_system_stats(logger: logging.Logger) -> dict[str, Any]:
    """Collect memory and CPU usage when psutil is available."""
    stats = {"system_memory_mb": 0, "cpu_usage_percent": 0}

    try:
        if PSUTIL_AVAILABLE:
            memory = psutil.virtual_memory()
            stats["system_memory_mb"] = round(memory.used / (1024 * 1024), 2)
            stats["cpu_usage_percent"] = psutil.cpu_percent(interval=1)
    except Exception as exc:
        logger.warning(f"Could not get system stats: {exc}")

    return stats


def calculate_overall_status(health_data: dict[str, Any]) -> str:
    """Derive a high-level dashboard status from collected health metrics."""
    try:
        total_docs = health_data.get("document_count", 0) + health_data.get(
            "deep_collection_count",
            0,
        )
        if total_docs == 0:
            return "Empty"

        if health_data.get("model_name") == "Unknown":
            return "Misconfigured"

        if health_data.get("clara_enabled", False):
            compression_ratio = health_data.get("compression_ratio", 0)
            if compression_ratio > 1.0:
                return "CLARA Inefficient"

            context_length = health_data.get("context_length_tokens", 0)
            max_context = health_data.get("max_context_length", 10000)
            if context_length > max_context:
                return "Context Overflow"

        if health_data.get("cpu_usage_percent", 0) > 90:
            return "Critical"

        return "Healthy"
    except Exception:
        return "Unknown"


def get_auto_pilot_status(
    config: dict[str, Any],
    logger: logging.Logger,
) -> dict[str, Any]:
    """Read the latest auto-pilot status file and summarize its dashboard fields."""
    status_data: dict[str, Any] = {
        "auto_pilot_enabled": True,
        "pilot_last_run": "Never",
        "pilot_confidence": "Not Run Yet",
        "pilot_score": "N/A",
        "pilot_archive_count": 0,
    }

    try:
        status_file = "logs/auto_pilot_status.json"
        if os.path.exists(status_file):
            with open(status_file, encoding="utf-8") as handle:
                pilot_data = json.load(handle)

            timestamp = pilot_data.get("timestamp", "")
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    status_data["pilot_last_run"] = dt.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    status_data["pilot_last_run"] = timestamp[:19]

            avg_score = pilot_data.get("avg_score", 0)
            status_data["pilot_score"] = f"{avg_score:.2f}/3"

            logs_config = config.get("logs", {})
            confidence_thresholds = logs_config.get("confidence_thresholds", {})
            high_min = confidence_thresholds.get("high_min", 0.8)
            medium_min = confidence_thresholds.get("medium_min", 0.5)

            if avg_score >= high_min:
                status_data["pilot_confidence"] = (
                    f"High Confidence ({status_data['pilot_score']})"
                )
            elif avg_score >= medium_min:
                status_data["pilot_confidence"] = (
                    f"Medium Confidence ({status_data['pilot_score']})"
                )
            else:
                status_data["pilot_confidence"] = (
                    f"Low Confidence ({status_data['pilot_score']})"
                )

        from src.utils import get_archive_count

        archive_folder = config.get("logs", {}).get("archive_folder", "logs/archive")
        status_data["pilot_archive_count"] = get_archive_count(archive_folder)
    except Exception as exc:
        logger.warning(f"Error reading auto-pilot status: {exc}")
        status_data["auto_pilot_enabled"] = False

    return status_data


def format_file_size(size_bytes: float) -> str:
    """Render a byte count in human-readable units."""
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB", "TB"]
    index = 0
    while size_bytes >= 1024.0 and index < len(size_names) - 1:
        size_bytes /= 1024.0
        index += 1

    return f"{size_bytes:.2f} {size_names[index]}"


def get_status_badge(status: str) -> str:
    """Map status names to existing dashboard badge glyphs."""
    status_badges = {
        "Healthy": "ðŸŸ¢",
        "Empty": "ðŸŸ¡",
        "Misconfigured": "ðŸŸ ",
        "Critical": "ðŸ”´",
        "Unknown": "âšª",
        "ONLINE": "ðŸŸ¢",
        "OFFLINE": "ðŸ”´",
        "FAST": "ðŸŸ¢",
        "SLOW": "ðŸ”´",
        "OK": "ðŸŸ¢",
        "LIMITED": "ðŸŸ¡",
    }
    return status_badges.get(status, "âšª")
