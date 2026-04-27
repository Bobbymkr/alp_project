"""
ALP Autonomous Learning Module.

This package now exposes its public surface lazily so lightweight imports such
as ``src.learning.cli`` do not eagerly initialize the entire learning stack.
"""

from importlib import import_module
from typing import Any

__version__ = "1.0.0"
__author__ = "ALP Team"

_EXPORT_MAP = {
    "Goal": ("src.learning.models", "Goal"),
    "GoalStatus": ("src.learning.models", "GoalStatus"),
    "GoalDecomposition": ("src.learning.models", "GoalDecomposition"),
    "ApprovedSource": ("src.learning.models", "ApprovedSource"),
    "SourceType": ("src.learning.models", "SourceType"),
    "DiscoveredResource": ("src.learning.models", "DiscoveredResource"),
    "ResourceStatus": ("src.learning.models", "ResourceStatus"),
    "ProcessingJob": ("src.learning.models", "ProcessingJob"),
    "JobStatus": ("src.learning.models", "JobStatus"),
    "LearnedResource": ("src.learning.models", "LearnedResource"),
    "EvaluationSession": ("src.learning.models", "EvaluationSession"),
    "EvaluationStatus": ("src.learning.models", "EvaluationStatus"),
    "BenchmarkQuestion": ("src.learning.models", "BenchmarkQuestion"),
    "GoalEngine": ("src.learning.goal_engine", "GoalEngine"),
    "GoalDecomposer": ("src.learning.goal_decomposer", "GoalDecomposer"),
    "SourceManager": ("src.learning.source_manager", "SourceManager"),
    "QueueManager": ("src.learning.queue_manager", "QueueManager"),
    "LearningProcessor": ("src.learning.learning_processor", "LearningProcessor"),
    "LearningEvaluator": ("src.learning.evaluator", "LearningEvaluator"),
    "TranscriptionService": ("src.learning.transcription", "TranscriptionService"),
    "WhisperTranscriber": ("src.learning.transcription", "WhisperTranscriber"),
    "AudioDownloader": ("src.learning.transcription", "AudioDownloader"),
    "TranscriptionResult": ("src.learning.transcription", "TranscriptionResult"),
    "TranscriptionError": ("src.learning.transcription", "TranscriptionError"),
    "AudioSourceType": ("src.learning.transcription", "SourceType"),
    "ActionableExtractor": ("src.learning.extraction", "ActionableExtractor"),
    "BatchExtractor": ("src.learning.extraction", "BatchExtractor"),
    "ExtractionResult": ("src.learning.extraction", "ExtractionResult"),
    "ExtractionError": ("src.learning.extraction", "ExtractionError"),
    "KeyInsight": ("src.learning.extraction", "KeyInsight"),
    "ActionItem": ("src.learning.extraction", "ActionItem"),
    "DecisionFramework": ("src.learning.extraction", "DecisionFramework"),
    "CrossReference": ("src.learning.extraction", "CrossReference"),
    "ContentType": ("src.learning.extraction", "ContentType"),
    "WebScraper": ("src.learning.scraping", "WebScraper"),
    "RateLimitedScraper": ("src.learning.scraping", "RateLimitedScraper"),
    "ScrapedContent": ("src.learning.scraping", "ScrapedContent"),
    "ScrapingError": ("src.learning.scraping", "ScrapingError"),
    "ContentQuality": ("src.learning.scraping", "ContentQuality"),
    "KnowledgeGraphPopulator": ("src.learning.kg_populator", "KnowledgeGraphPopulator"),
    "create_kg_populator": ("src.learning.kg_populator", "create_kg_populator"),
}

__all__ = list(_EXPORT_MAP)


def __getattr__(name: str) -> Any:
    """Load public learning exports on demand."""
    if name not in _EXPORT_MAP:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module_name, attribute_name = _EXPORT_MAP[name]
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """Expose lazy exports to interactive tooling."""
    return sorted(list(globals().keys()) + __all__)
