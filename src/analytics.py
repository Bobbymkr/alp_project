"""
Analytics Module for ALP - Performance Monitoring & System Health
Version: 2.0 (Week 10 - THE TUNER)
Description: Provides system metrics, performance testing, tuning, and dashboard data
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

Week 10 Enhancements:
- Precise retrieval vs generation timing (instrumented separately)
- Performance tuning utilities
- Tuning results logging
- Vulnerability detection (Chunk Overflow, Truncation, etc.)
"""

import json
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import yaml

try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

# Import CLARA fallback manager
try:
    from src.clara_fallback import CLARAFallbackManager

    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False
    logging.warning("CLARA fallback manager not available in analytics")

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

            with open(self.config_path, encoding="utf-8") as f:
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
            # CLARA-specific metrics
            "clara_enabled": False,
            "context_length_tokens": 0,
            "deep_collection_count": 0,
            "compression_ratio": 0.0,
            "retrieval_mode": "standard",
        }

        try:
            # 1. Model Information
            model_config = self.config.get("model", {})
            health_data["model_name"] = model_config.get("llm_model_name", "Unknown")
            health_data["device"] = model_config.get("embedding_device", "Unknown")

            # 1.5. CLARA Configuration
            clara_config = self.config.get("clara", {})
            health_data["clara_enabled"] = clara_config.get("enabled", False)
            health_data["compression_threshold"] = clara_config.get(
                "compression_threshold", 4096
            )
            health_data["max_context_length"] = clara_config.get(
                "max_context_length", 10000
            )

            # 2. Database Information
            db_path = self.config.get("paths", {}).get(
                "chroma_db_dir", "data/chroma_db"
            )
            health_data.update(self._get_database_stats(db_path))

            # 2.5. CLARA Database Information
            if health_data["clara_enabled"]:
                health_data.update(self._get_clara_stats(db_path))

            # 3. System Information
            if PSUTIL_AVAILABLE:
                health_data.update(self._get_system_stats())

            # 4. Auto-Pilot Status
            health_data.update(self._get_auto_pilot_status())

            # 5. Overall Status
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
                for root, _dirs, files in os.walk(db_path):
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
                        # ChromaDB connection failed - log but don't crash
                        self.logger.warning(f"Could not connect to ChromaDB for stats: {e}")
                        # Try to estimate document count from file system if possible
                        stats["document_count"] = 0
                        stats["collection_count"] = 0
                        stats["db_connection_error"] = str(e)

        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")
            stats["error"] = str(e)

        return stats

    def _get_clara_stats(self, db_path: str) -> Dict[str, Any]:
        """
        Get CLARA-specific statistics from both collections.

        Args:
            db_path: Path to ChromaDB directory

        Returns:
            Dictionary with CLARA statistics
        """
        clara_stats = {
            "deep_collection_count": 0,
            "context_length_tokens": 0,
            "compression_ratio": 0.0,
            "retrieval_mode": "standard",
        }

        if not CHROMADB_AVAILABLE:
            clara_stats["error"] = "ChromaDB not available for CLARA stats"
            return clara_stats

        try:
            # Connect to ChromaDB
            client = chromadb.PersistentClient(
                path=db_path,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )

            # Get deep collection stats
            clara_config = self.config.get("clara", {})
            deep_collection_name = clara_config.get(
                "deep_collection_name", "alp_deep_knowledge_base"
            )

            try:
                deep_collection = client.get_collection(name=deep_collection_name)
                clara_stats["deep_collection_count"] = deep_collection.count()
            except Exception:
                clara_stats["deep_collection_count"] = 0

            # Calculate estimated context length (rough estimation)
            try:
                standard_collection = client.get_collection(name="alp_knowledge_base")
                standard_count = standard_collection.count()
            except Exception:
                standard_count = 0

            # Estimate tokens: 1 token ≈ 4 characters, average chunk ≈ 500 chars
            estimated_tokens_per_chunk = 125
            clara_stats["context_length_tokens"] = (
                standard_count * estimated_tokens_per_chunk
            )

            # Calculate compression ratio if both collections have data
            if clara_stats["deep_collection_count"] > 0 and standard_count > 0:
                # Memory tokens vs original chunks
                clara_stats["compression_ratio"] = (
                    clara_stats["deep_collection_count"] / standard_count
                )

            # Determine recommended retrieval mode
            clara_threshold = clara_config.get("compression_threshold", 4096)
            if clara_stats["context_length_tokens"] > clara_threshold:
                clara_stats["retrieval_mode"] = "clara"
            else:
                clara_stats["retrieval_mode"] = "standard"

        except Exception as e:
            self.logger.warning(f"Error getting CLARA stats (ChromaDB connection issue): {e}")
            clara_stats["error"] = "ChromaDB connection failed"
            # Return safe defaults
            clara_stats["deep_collection_count"] = 0
            clara_stats["context_length_tokens"] = 0
            clara_stats["retrieval_mode"] = "unknown"

        return clara_stats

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
        Calculate overall system status based on health metrics including CLARA.

        Args:
            health_data: System health data

        Returns:
            Overall status string
        """
        try:
            # Check if database is empty
            total_docs = health_data.get("document_count", 0) + health_data.get(
                "deep_collection_count", 0
            )
            if total_docs == 0:
                return "Empty"

            # Check if model is configured
            if health_data.get("model_name") == "Unknown":
                return "Misconfigured"

            # Check CLARA-specific issues
            if health_data.get("clara_enabled", False):
                # Check compression ratio
                compression_ratio = health_data.get("compression_ratio", 0)
                if compression_ratio > 1.0:
                    # Memory tokens exceed original chunks (compression failed)
                    return "CLARA Inefficient"

                # Check if context length exceeds limits
                context_length = health_data.get("context_length_tokens", 0)
                max_context = health_data.get("max_context_length", 10000)
                if context_length > max_context:
                    return "Context Overflow"

            # Check system resources
            cpu_usage = health_data.get("cpu_usage_percent", 0)
            if cpu_usage > 90:
                return "Critical"

            # Everything looks good
            return "Healthy"

        except Exception:
            return "Unknown"

    def _get_auto_pilot_status(self) -> Dict[str, Any]:
        """
        Get auto-pilot status from the status file.

        Returns:
            Dictionary with auto-pilot metrics for dashboard display
        """
        status_data = {
            "auto_pilot_enabled": True,
            "pilot_last_run": "Never",
            "pilot_confidence": "Not Run Yet",
            "pilot_score": "N/A",
            "pilot_archive_count": 0,
        }

        try:
            # Read auto-pilot status file
            status_file = "logs/auto_pilot_status.json"
            if os.path.exists(status_file):
                with open(status_file, encoding="utf-8") as f:
                    pilot_data = json.load(f)

                # Extract metrics
                timestamp = pilot_data.get("timestamp", "")
                if timestamp:
                    # Format timestamp for display
                    try:
                        dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                        status_data["pilot_last_run"] = dt.strftime("%Y-%m-%d %H:%M")
                    except Exception:
                        status_data["pilot_last_run"] = timestamp[:19]  # Fallback

                avg_score = pilot_data.get("avg_score", 0)
                status_data["pilot_score"] = f"{avg_score:.2f}/3"

                # Determine confidence level using configurable thresholds
                logs_config = self.config.get("logs", {})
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

            # Count archive files
            from src.utils import get_archive_count

            archive_folder = self.config.get("logs", {}).get(
                "archive_folder", "logs/archive"
            )
            status_data["pilot_archive_count"] = get_archive_count(archive_folder)
            status_data["pilot_archive_count"] = get_archive_count(archive_folder)

        except Exception as e:
            self.logger.warning(f"Error reading auto-pilot status: {str(e)}")
            status_data["auto_pilot_enabled"] = False

        return status_data

    def run_latency_test(
        self, test_query: str = "What is this document about?"
    ) -> Dict[str, float]:
        """
        Run performance tests for retrieval and generation latency.

        Week 10 Enhancement: Precise timing with separate retrieval and generation measurements.

        Args:
            test_query: Test query for performance measurement

        Returns:
            Dictionary with latency measurements in seconds
        """
        latency_data = {
            "retrieval_time": 0.0,
            "generation_time": 0.0,
            "total_time": 0.0,
            "answer_length": 0,
            "chunks_retrieved": 0,
            "is_complete": False,
        }

        if not self.config:
            return latency_data

        try:
            from src.chat import create_chat_engine

            # Create chat engine
            chat_engine = create_chat_engine(self.config, self.logger)

            if not chat_engine:
                return latency_data

            # PRECISE TIMING: Measure retrieval separately
            total_start = time.time()

            # Step 1: Retrieval timing
            retrieval_start = time.time()
            chunks = chat_engine.retrieve_context(test_query)
            retrieval_end = time.time()
            latency_data["retrieval_time"] = retrieval_end - retrieval_start
            latency_data["chunks_retrieved"] = len(chunks) if chunks else 0

            # Step 2: Context formatting (minimal time, included in generation)
            context = chat_engine.format_context(chunks) if chunks else ""
            prompt = chat_engine.build_prompt(test_query, context)

            # Step 3: Generation timing
            generation_start = time.time()
            answer = chat_engine.generate_answer(prompt)
            generation_end = time.time()
            latency_data["generation_time"] = generation_end - generation_start

            total_end = time.time()
            latency_data["total_time"] = total_end - total_start

            # Answer quality metrics
            latency_data["answer_length"] = len(answer) if answer else 0
            latency_data["is_complete"] = (
                answer and len(answer.strip()) > 0 and answer.strip()[-1] in ".!?\"'"
            )

            self.logger.info(
                f"Latency test completed: Retrieval={latency_data['retrieval_time']:.3f}s, "
                f"Generation={latency_data['generation_time']:.2f}s, "
                f"Total={latency_data['total_time']:.2f}s"
            )

        except Exception as e:
            self.logger.error(f"Error during latency test: {e}")

        return latency_data

    def run_precise_latency_test(
        self, test_query: str = "What is this document about?"
    ) -> Dict[str, Any]:
        """
        Run a comprehensive latency test with detailed breakdown.

        Week 10: THE TUNER - Precise instrumentation for optimization.

        Args:
            test_query: Test query for performance measurement

        Returns:
            Dictionary with detailed latency breakdown and quality metrics
        """
        result = {
            "timestamp": datetime.now().isoformat(),
            "test_query": test_query,
            "timings": {
                "retrieval_time": 0.0,
                "context_format_time": 0.0,
                "prompt_build_time": 0.0,
                "generation_time": 0.0,
                "total_time": 0.0,
            },
            "metrics": {
                "chunks_retrieved": 0,
                "context_length": 0,
                "prompt_length": 0,
                "answer_length": 0,
            },
            "quality": {
                "is_complete": False,
                "ends_with_punctuation": False,
                "rating": "Unknown",
            },
            "config": {
                "chunk_size": 0,
                "max_tokens": 0,
                "device": "Unknown",
            },
            "vulnerabilities": [],
            "success": False,
        }

        if not self.config:
            result["error"] = "Configuration not loaded"
            return result

        try:
            from src.chat import create_chat_engine

            # Record config settings
            result["config"]["chunk_size"] = self.config.get("text_processing", {}).get(
                "chunk_size", 500
            )
            result["config"]["max_tokens"] = self.config.get("model", {}).get(
                "llm_max_tokens", 512
            )
            result["config"]["device"] = self.config.get("model", {}).get(
                "embedding_device", "cpu"
            )

            # Create chat engine
            chat_engine = create_chat_engine(self.config, self.logger)
            if not chat_engine:
                result["error"] = "Failed to create chat engine"
                return result

            total_start = time.time()

            # Step 1: Retrieval
            t1 = time.time()
            chunks = chat_engine.retrieve_context(test_query)
            t2 = time.time()
            result["timings"]["retrieval_time"] = t2 - t1
            result["metrics"]["chunks_retrieved"] = len(chunks) if chunks else 0

            # Step 2: Context formatting
            t3 = time.time()
            context = chat_engine.format_context(chunks) if chunks else ""
            t4 = time.time()
            result["timings"]["context_format_time"] = t4 - t3
            result["metrics"]["context_length"] = len(context)

            # Step 3: Prompt building
            t5 = time.time()
            prompt = chat_engine.build_prompt(test_query, context)
            t6 = time.time()
            result["timings"]["prompt_build_time"] = t6 - t5
            result["metrics"]["prompt_length"] = len(prompt)

            # Step 4: Generation
            t7 = time.time()
            answer = chat_engine.generate_answer(prompt)
            t8 = time.time()
            result["timings"]["generation_time"] = t8 - t7
            result["metrics"]["answer_length"] = len(answer) if answer else 0

            total_end = time.time()
            result["timings"]["total_time"] = total_end - total_start

            # Quality assessment
            if answer and len(answer.strip()) > 0:
                result["quality"]["ends_with_punctuation"] = (
                    answer.strip()[-1] in ".!?\"'"
                )
                result["quality"]["is_complete"] = result["quality"][
                    "ends_with_punctuation"
                ]

                # Rate quality
                answer_len = len(answer.strip())
                if answer_len < 50:
                    result["quality"]["rating"] = "Bad"
                elif answer_len < 100:
                    result["quality"]["rating"] = "OK"
                elif answer_len < 300:
                    result["quality"]["rating"] = "Good"
                else:
                    result["quality"]["rating"] = "Excellent"

                # Downgrade if truncated
                if not result["quality"]["is_complete"]:
                    if result["quality"]["rating"] in ["Good", "Excellent"]:
                        result["quality"]["rating"] = "OK"

            # Vulnerability detection
            result["vulnerabilities"] = self._detect_vulnerabilities(result)

            result["success"] = True

        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"Error in precise latency test: {e}")

        return result

    def _detect_vulnerabilities(self, test_result: Dict[str, Any]) -> List[str]:
        """
        Detect performance vulnerabilities based on test results.

        Week 10: Vulnerability Checklist implementation.

        Args:
            test_result: Results from latency test

        Returns:
            List of detected vulnerability warnings
        """
        vulnerabilities = []

        timings = test_result.get("timings", {})
        quality = test_result.get("quality", {})
        config = test_result.get("config", {})

        # VULNERABILITY 1: Chunk Overflow
        retrieval_time = timings.get("retrieval_time", 0)
        if retrieval_time > 5.0:
            vulnerabilities.append(
                f"CHUNK_OVERFLOW: Retrieval took {retrieval_time:.1f}s (>5s). "
                f"Consider reducing chunk_size from {config.get('chunk_size', 'unknown')}"
            )

        # VULNERABILITY 2: Truncation Error
        if not quality.get("ends_with_punctuation", True):
            vulnerabilities.append(
                f"TRUNCATION: Answer may be cut off (no ending punctuation). "
                f"Consider increasing max_tokens from {config.get('max_tokens', 'unknown')}"
            )

        # VULNERABILITY 3: Slow Generation
        generation_time = timings.get("generation_time", 0)
        if generation_time > 60.0:
            vulnerabilities.append(
                f"SLOW_GENERATION: Generation took {generation_time:.1f}s (>60s on CPU). "
                f"Consider reducing max_tokens or using GPU"
            )

        # VULNERABILITY 4: Empty Response
        answer_length = test_result.get("metrics", {}).get("answer_length", 0)
        if answer_length < 20:
            vulnerabilities.append(
                f"EMPTY_RESPONSE: Answer too short ({answer_length} chars). "
                f"Check if documents are ingested and relevant"
            )

        # VULNERABILITY 5: No Chunks Retrieved
        chunks = test_result.get("metrics", {}).get("chunks_retrieved", 0)
        if chunks == 0:
            vulnerabilities.append(
                "NO_CONTEXT: No relevant chunks found. "
                "Ensure documents are ingested and query is relevant"
            )

        return vulnerabilities

    def get_tuning_config(self) -> Dict[str, Any]:
        """
        Get current tuning-related configuration values.

        Returns:
            Dictionary with tuning parameters
        """
        if not self.config:
            return {}

        return {
            "chunk_size": self.config.get("text_processing", {}).get("chunk_size", 500),
            "chunk_overlap": self.config.get("text_processing", {}).get(
                "chunk_overlap", 50
            ),
            "max_tokens": self.config.get("model", {}).get("llm_max_tokens", 512),
            "temperature": self.config.get("model", {}).get("llm_temperature", 0.1),
            "device": self.config.get("model", {}).get("embedding_device", "cpu"),
            "retrieval_top_k": self.config.get("rag", {}).get("retrieval_top_k", 5),
            "tuning_targets": self.config.get("tuning", {}),
        }

    def log_tuning_result(
        self,
        test_type: str,
        param_name: str,
        param_value: Any,
        latency: Dict[str, float],
        quality: str,
        notes: str = "",
    ) -> bool:
        """
        Log a tuning test result to the tuning results file.

        Args:
            test_type: Type of test (CHUNK_SIZE, MAX_TOKENS, etc.)
            param_name: Parameter being tested
            param_value: Value of the parameter
            latency: Latency measurements
            quality: Quality rating
            notes: Additional notes

        Returns:
            True if logged successfully
        """
        try:
            results_file = self.config.get("tuning", {}).get(
                "results_file", "logs/tuning_results.txt"
            )

            timestamp = datetime.now().isoformat()

            with open(results_file, "a", encoding="utf-8") as f:
                f.write(f"\n[{timestamp}] {test_type}: {param_name}={param_value}\n")
                f.write(f"  Retrieval: {latency.get('retrieval_time', 0):.3f}s | ")
                f.write(f"Generation: {latency.get('generation_time', 0):.1f}s | ")
                f.write(f"Total: {latency.get('total_time', 0):.1f}s | ")
                f.write(f"Quality: {quality}\n")
                if notes:
                    f.write(f"  Notes: {notes}\n")

            self.logger.info(
                f"Tuning result logged: {test_type} {param_name}={param_value}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to log tuning result: {e}")
            return False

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


def run_precise_latency_test(
    test_query: str = "What is this document about?",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> Dict[str, Any]:
    """
    Convenience function to run precise latency tests with detailed breakdown.

    Week 10: THE TUNER - Precise instrumentation for optimization.

    Args:
        test_query: Test query for performance measurement
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        Detailed latency measurements and quality metrics
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine.run_precise_latency_test(test_query)


def get_tuning_config(
    config_path: str = "config.yaml", logger: Optional[logging.Logger] = None
) -> Dict[str, Any]:
    """
    Convenience function to get tuning configuration.

    Args:
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        Tuning configuration dictionary
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine.get_tuning_config()


def log_tuning_result(
    test_type: str,
    param_name: str,
    param_value: Any,
    latency: Dict[str, float],
    quality: str,
    notes: str = "",
    config_path: str = "config.yaml",
    logger: Optional[logging.Logger] = None,
) -> bool:
    """
    Convenience function to log tuning results.

    Args:
        test_type: Type of test (CHUNK_SIZE, MAX_TOKENS, etc.)
        param_name: Parameter being tested
        param_value: Value of the parameter
        latency: Latency measurements
        quality: Quality rating
        notes: Additional notes
        config_path: Path to configuration file
        logger: Optional logger instance

    Returns:
        True if logged successfully
    """
    engine = AnalyticsEngine(config_path, logger)
    return engine.log_tuning_result(
        test_type, param_name, param_value, latency, quality, notes
    )
