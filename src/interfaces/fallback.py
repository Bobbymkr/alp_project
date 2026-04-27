"""
Fallback Manager Interface.

Defines the contract for fallback/hardware adaptation in ALP.
Enables graceful degradation when primary systems are unavailable.

Example:
    >>> class MyFallbackManager(ABCFallbackManager):
    ...     def should_fallback(self, context: FallbackContext) -> bool:
    ...         pass  # Implementation here
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class FallbackReason(Enum):
    """Reasons why fallback might be triggered.

    Attributes:
        GPU_UNAVAILABLE: No GPU available for processing.
        MEMORY_INSUFFICIENT: Not enough memory for model.
        MODEL_UNAVAILABLE: Requested model not installed.
        SERVICE_UNAVAILABLE: LLM service not reachable.
        RATE_LIMITED: Rate limit exceeded.
        TIMEOUT: Operation timed out.
    """

    GPU_UNAVAILABLE = "gpu_unavailable"
    MEMORY_INSUFFICIENT = "memory_insufficient"
    MODEL_UNAVAILABLE = "model_unavailable"
    SERVICE_UNAVAILABLE = "service_unavailable"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"


class FallbackTarget(Enum):
    """What to fall back to.

    Attributes:
        CPU: Use CPU instead of GPU.
        SMALLER_MODEL: Use a smaller model.
        STANDARD_MODE: Use standard instead of deep mode.
        CACHED_RESPONSE: Use cached response if available.
        ERROR: Raise an error (no fallback).
    """

    CPU = "cpu"
    SMALLER_MODEL = "smaller_model"
    STANDARD_MODE = "standard_mode"
    CACHED_RESPONSE = "cached_response"
    ERROR = "error"


@dataclass(frozen=True)
class FallbackConfig:
    """Configuration for fallback behavior.

    Attributes:
        enable_gpu_fallback: Enable CPU fallback when GPU unavailable.
        enable_model_fallback: Enable smaller model fallback.
        enable_timeout_fallback: Enable fallback on timeout.
        memory_threshold_mb: Memory threshold in MB for fallback.
        timeout_seconds: Timeout threshold in seconds.
    """

    enable_gpu_fallback: bool = True
    enable_model_fallback: bool = True
    enable_timeout_fallback: bool = True
    memory_threshold_mb: int = 2048
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class FallbackResult:
    """Result of a fallback decision.

    Attributes:
        should_fallback: Whether fallback should occur.
        target: What to fall back to.
        reason: Why fallback is being triggered.
        recommended_model: Model to use after fallback.
        message: Human-readable message about the decision.
    """

    should_fallback: bool
    target: FallbackTarget
    reason: FallbackReason | None = None
    recommended_model: str | None = None
    message: str | None = None


@dataclass(frozen=True)
class HardwareReport:
    """Report on available hardware resources.

    Attributes:
        has_gpu: Whether GPU is available.
        gpu_name: Name of the GPU (if available).
        gpu_memory_mb: GPU memory in MB.
        system_memory_mb: System RAM in MB.
        available_models: List of available models.
    """

    has_gpu: bool
    gpu_name: str | None = None
    gpu_memory_mb: int = 0
    system_memory_mb: int = 0
    available_models: list[str] | None = None


class FallbackError(Exception):
    """Base exception for fallback manager errors."""

    pass


class ABCFallbackManager(ABC):
    """Abstract base class for fallback management.

    This interface defines the contract that all fallback
    implementations must follow. It enables:

    - Graceful degradation when primary systems fail
    - Hardware adaptation (GPU → CPU, etc.)
    - Model fallback (large → small models)
    - Unified fallback decision API

    Implementations should consider multiple signals:
    - Hardware availability
    - Memory usage
    - Model availability
    - Service health
    """

    @abstractmethod
    def should_fallback(
        self,
        reason: FallbackReason,
        config: FallbackConfig | None = None,
    ) -> FallbackResult:
        """Determine if fallback should occur.

        Args:
            reason: The reason triggering the fallback check.
            config: Optional fallback configuration.

        Returns:
            FallbackResult with decision and recommended action.
        """
        ...

    @abstractmethod
    def get_hardware_report(self) -> HardwareReport:
        """Get current hardware capability report.

        Returns:
            HardwareReport with GPU, memory, and model availability.

        Raises:
            FallbackError: On failure to get hardware info.
        """
        ...

    @abstractmethod
    def get_performance_recommendations(
        self,
        current_model: str,
        current_mode: str,
    ) -> list[str]:
        """Get recommendations for better performance.

        Args:
            current_model: Currently used model.
            current_mode: Current processing mode.

        Returns:
            List of recommendation strings.

        Raises:
            FallbackError: On failure to generate recommendations.
        """
        ...

    @abstractmethod
    def check_memory_availability(
        self,
        required_mb: int,
    ) -> bool:
        """Check if sufficient memory is available.

        Args:
            required_mb: Required memory in megabytes.

        Returns:
            True if sufficient memory is available.
        """
        ...

    @abstractmethod
    def optimize_settings(
        self,
        target_mode: str,
    ) -> dict[str, str]:
        """Optimize settings for a target mode.

        Args:
            target_mode: Target mode (e.g., 'fast', 'quality', 'balanced').

        Returns:
            Dictionary of optimized settings.

        Raises:
            FallbackError: On failure to optimize settings.
        """
        ...

    @abstractmethod
    def monitor_performance(self) -> dict[str, float]:
        """Monitor current performance metrics.

        Returns:
            Dictionary with performance metrics including:
            - latency_ms: Average latency in milliseconds
            - memory_usage_mb: Current memory usage
            - gpu_utilization: GPU utilization percentage

        Raises:
            FallbackError: On failure to monitor performance.
        """
        ...
