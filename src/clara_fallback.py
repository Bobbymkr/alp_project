"""
CLARA Fallback Mechanisms Module
Handles CPU/GPU transitions and graceful degradation
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional

try:
    import psutil

    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

try:
    import torch

    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


class CLARAFallbackManager:
    """
    Manages intelligent fallback mechanisms for CLARA operations.

    This class handles:
    - Hardware detection and capability assessment
    - Memory monitoring and optimization
    - Graceful degradation when resources are limited
    - Performance-based routing decisions
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize fallback manager.

        Args:
            config: Configuration dictionary
            logger: Logger instance
        """
        self.config = config
        self.logger = logger
        self.hardware_profile = self._detect_hardware_capabilities()
        self.performance_history = []

        # Load CLARA fallback settings
        clara_config = config.get("clara", {})
        self.cpu_fallback_enabled = clara_config.get("cpu_fallback_enabled", True)
        self.auto_switch_threshold = clara_config.get("auto_switch_threshold", 8192)
        self.max_memory_usage = clara_config.get(
            "max_memory_usage", 0.8
        )  # 80% of available

        self.logger.info(f"Fallback manager initialized: {self.hardware_profile}")

    def _detect_hardware_capabilities(self) -> Dict[str, Any]:
        """
        Detect hardware capabilities for intelligent routing.

        Returns:
            Dictionary with hardware profile information
        """
        profile = {
            "has_gpu": False,
            "gpu_memory_gb": 0,
            "cpu_cores": 0,
            "system_memory_gb": 0,
            "recommend_clara": False,
            "performance_class": "unknown",
        }

        try:
            # CPU detection
            if PSUTIL_AVAILABLE:
                profile["cpu_cores"] = psutil.cpu_count()
                memory = psutil.virtual_memory()
                profile["system_memory_gb"] = memory.total / (1024**3)

            # GPU detection
            if TORCH_AVAILABLE:
                if torch.cuda.is_available():
                    profile["has_gpu"] = True
                    gpu_count = torch.cuda.device_count()
                    if gpu_count > 0:
                        gpu_props = torch.cuda.get_device_properties(0)
                        profile["gpu_memory_gb"] = gpu_props.total_memory / (1024**3)

            # Determine performance class and CLARA recommendation
            if profile["has_gpu"] and profile["gpu_memory_gb"] >= 4:
                profile["performance_class"] = "high"
                profile["recommend_clara"] = True
            elif profile["system_memory_gb"] >= 8:
                profile["performance_class"] = "medium"
                profile["recommend_clara"] = True
            else:
                profile["performance_class"] = "low"
                profile["recommend_clara"] = False

        except Exception as e:
            self.logger.warning(f"Hardware detection failed: {e}")

        return profile

    def should_use_clara(
        self, context_size: int, query_complexity: str = "simple"
    ) -> bool:
        """
        Determine if CLARA should be used based on hardware and context.

        Args:
            context_size: Size of context in tokens
            query_complexity: Complexity level of query

        Returns:
            True if CLARA should be used, False otherwise
        """
        # Check if hardware supports CLARA
        if not self.hardware_profile["recommend_clara"]:
            self.logger.info("Hardware profile recommends against CLARA usage")
            return False

        # Check context size threshold
        if context_size < self.auto_switch_threshold:
            self.logger.info(
                f"Context size {context_size} below threshold {self.auto_switch_threshold}"
            )
            return False

        # Check memory availability
        if not self._check_memory_availability():
            self.logger.warning("Insufficient memory for CLARA operations")
            return False

        # Check query complexity
        if query_complexity == "simple":
            self.logger.info("Simple query, using standard mode")
            return False

        return True

    def _check_memory_availability(self) -> bool:
        """
        Check if sufficient memory is available for CLARA operations.

        Returns:
            True if sufficient memory, False otherwise
        """
        if not PSUTIL_AVAILABLE:
            return True  # Assume sufficient if we can't check

        try:
            memory = psutil.virtual_memory()
            usage_ratio = memory.percent / 100.0

            if usage_ratio > self.max_memory_usage:
                self.logger.warning(
                    f"Memory usage {usage_ratio:.1%} exceeds threshold {self.max_memory_usage:.1%}"
                )
                return False

            return True

        except Exception as e:
            self.logger.warning(f"Memory check failed: {e}")
            return True  # Assume sufficient on error

    def get_optimal_device(self, prefer_gpu: bool = True) -> str:
        """
        Get optimal device for CLARA operations.

        Args:
            prefer_gpu: Whether to prefer GPU if available

        Returns:
            Device string ("cuda" or "cpu")
        """
        if not prefer_gpu:
            return "cpu"

        if (
            self.hardware_profile["has_gpu"]
            and self.hardware_profile["gpu_memory_gb"] >= 4
        ):
            return "cuda"

        if self.cpu_fallback_enabled:
            self.logger.info("GPU not available or insufficient, using CPU fallback")
            return "cpu"

        self.logger.error("No suitable device available for CLARA operations")
        return "none"

    def monitor_performance(
        self, operation: str, duration: float, success: bool
    ) -> None:
        """
        Monitor performance of CLARA operations for adaptive routing.

        Args:
            operation: Type of operation (compression, retrieval, etc.)
            duration: Time taken in seconds
            success: Whether operation was successful
        """
        record = {
            "timestamp": time.time(),
            "operation": operation,
            "duration": duration,
            "success": success,
            "hardware_class": self.hardware_profile["performance_class"],
        }

        self.performance_history.append(record)

        # Keep only recent history (last 100 operations)
        if len(self.performance_history) > 100:
            self.performance_history = self.performance_history[-100:]

        # Log performance warning if operation is slow
        if operation == "compression" and duration > 60:
            self.logger.warning(f"Slow compression detected: {duration:.2f}s")
        elif operation == "retrieval" and duration > 10:
            self.logger.warning(f"Slow retrieval detected: {duration:.2f}s")

    def should_fallback_to_standard(self, recent_failures: int = 3) -> bool:
        """
        Determine if should fallback to standard mode based on recent performance.

        Args:
            recent_failures: Number of recent failures to trigger fallback

        Returns:
            True if should fallback, False otherwise
        """
        if len(self.performance_history) < recent_failures:
            return False

        # Check recent failures
        recent_operations = self.performance_history[-recent_failures:]
        failure_count = sum(1 for op in recent_operations if not op["success"])

        if failure_count >= recent_failures:
            self.logger.warning(
                f"Too many recent failures ({failure_count}), falling back to standard mode"
            )
            return True

        return False

    def get_performance_recommendations(self) -> List[str]:
        """
        Get performance optimization recommendations based on current profile.

        Returns:
            List of recommendation strings
        """
        recommendations = []

        profile = self.hardware_profile

        # Memory recommendations
        if profile["system_memory_gb"] < 8:
            recommendations.append(
                "Consider upgrading system memory to 8GB+ for better CLARA performance"
            )

        # GPU recommendations
        if not profile["has_gpu"]:
            recommendations.append(
                "Consider adding GPU for significant CLARA performance improvements"
            )
        elif profile["gpu_memory_gb"] < 4:
            recommendations.append(
                "Consider GPU with 4GB+ memory for optimal CLARA performance"
            )

        # Performance class recommendations
        if profile["performance_class"] == "low":
            recommendations.extend(
                [
                    "Use smaller batch sizes for compression",
                    "Reduce max_context_length in configuration",
                    "Consider disabling CLARA for very large documents",
                ]
            )
        elif profile["performance_class"] == "medium":
            recommendations.extend(
                [
                    "Monitor memory usage during CLARA operations",
                    "Use CPU fallback when GPU memory is limited",
                ]
            )

        # Configuration recommendations
        clara_config = self.config.get("clara", {})
        if clara_config.get("compression_threshold", 4096) < 2000:
            recommendations.append(
                "Consider increasing compression_threshold to reduce unnecessary standard retrievals"
            )

        return recommendations

    def optimize_settings(self) -> Dict[str, Any]:
        """
        Optimize CLARA settings based on hardware profile.

        Returns:
            Dictionary with optimized settings
        """
        optimized_settings = {}

        profile = self.hardware_profile

        # Batch size optimization
        if profile["performance_class"] == "low":
            optimized_settings["batch_compression_size"] = 2
        elif profile["performance_class"] == "medium":
            optimized_settings["batch_compression_size"] = 4
        else:  # high
            optimized_settings["batch_compression_size"] = 8

        # Memory token size optimization
        if profile["gpu_memory_gb"] < 4:
            optimized_settings["memory_token_size"] = 128  # Smaller for limited GPU
        else:
            optimized_settings["memory_token_size"] = 256  # Standard size

        # Compression threshold optimization
        if profile["system_memory_gb"] < 8:
            optimized_settings["compression_threshold"] = 2000  # Earlier compression
        else:
            optimized_settings["compression_threshold"] = 4096  # Standard threshold

        self.logger.info(f"Optimized settings: {optimized_settings}")
        return optimized_settings

    def get_hardware_report(self) -> str:
        """
        Get formatted hardware capability report.

        Returns:
            Formatted string with hardware information
        """
        profile = self.hardware_profile

        report = f"""
CLARA Hardware Capability Report
=============================

System Configuration:
- CPU Cores: {profile["cpu_cores"]}
- System Memory: {profile["system_memory_gb"]:.1f} GB
- GPU Available: {"Yes" if profile["has_gpu"] else "No"}
- GPU Memory: {profile["gpu_memory_gb"]:.1f} GB
- Performance Class: {profile["performance_class"].upper()}
- CLARA Recommended: {"Yes" if profile["recommend_clara"] else "No"}

Optimization Recommendations:
{chr(10).join(f"- {rec}" for rec in self.get_performance_recommendations())}

Current Settings:
- CPU Fallback: {"Enabled" if self.cpu_fallback_enabled else "Disabled"}
- Auto Switch Threshold: {self.auto_switch_threshold} tokens
- Max Memory Usage: {self.max_memory_usage:.0%}
        """.strip()

        return report

    def cleanup_resources(self) -> None:
        """
        Clean up resources and optimize memory usage.
        """
        try:
            if TORCH_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()
                self.logger.info("GPU cache cleared")

            if PSUTIL_AVAILABLE:
                # Force garbage collection
                import gc

                gc.collect()
                self.logger.debug("Memory garbage collection triggered")

        except Exception as e:
            self.logger.warning(f"Resource cleanup failed: {e}")


def create_fallback_manager(
    config: Dict[str, Any], logger: logging.Logger
) -> CLARAFallbackManager:
    """
    Convenience function to create fallback manager.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        CLARAFallbackManager instance
    """
    return CLARAFallbackManager(config, logger)


if __name__ == "__main__":
    # Test fallback manager
    import sys
    import os

    # Add project root to path
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if PROJECT_ROOT not in sys.path:
        sys.path.insert(0, PROJECT_ROOT)

    from src.utils import load_config, setup_logging_advanced

    config = load_config()
    logger = setup_logging_advanced(config)

    fallback_manager = create_fallback_manager(config, logger)
    print(fallback_manager.get_hardware_report())
