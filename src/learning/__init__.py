"""
ALP Autonomous Learning Module

This module transforms ALP into an autonomous learning partner that:
- Discovers relevant content from approved sources
- Processes content locally (transcription, chunking, embedding)
- Extracts actionable insights
- Evaluates learning through benchmark testing
- Maintains zero-retention (only title + source + embeddings stored)

Architecture:
- Goal Engine: State machine for learning goals
- Source Manager: Approved source tracking with trust scores
- Queue Manager: Resource approval workflow
- Learning Processor: Content processing pipeline
- Evaluator: Benchmark-based knowledge assessment

Usage:
    from src.learning import GoalEngine, SourceManager, LearningProcessor

    engine = GoalEngine(db_session)
    goal = await engine.create_goal(
        description="Master DeFi yield strategies",
        deadline=datetime.now() + timedelta(days=30),
        domains=["finance"]
    )
"""

__version__ = "1.0.0"
__author__ = "ALP Team"

from src.learning.models import (
    Goal,
    GoalStatus,
    GoalDecomposition,
    ApprovedSource,
    SourceType,
    DiscoveredResource,
    ResourceStatus,
    ProcessingJob,
    JobStatus,
    LearnedResource,
    EvaluationSession,
    EvaluationStatus,
    BenchmarkQuestion,
)

from src.learning.goal_engine import GoalEngine
from src.learning.goal_decomposer import GoalDecomposer
from src.learning.source_manager import SourceManager
from src.learning.queue_manager import QueueManager
from src.learning.learning_processor import LearningProcessor
from src.learning.evaluator import LearningEvaluator

# Phase 3 modules
from src.learning.transcription import (
    TranscriptionService,
    WhisperTranscriber,
    AudioDownloader,
    TranscriptionResult,
    TranscriptionError,
    SourceType as AudioSourceType,
)

from src.learning.extraction import (
    ActionableExtractor,
    BatchExtractor,
    ExtractionResult,
    ExtractionError,
    KeyInsight,
    ActionItem,
    DecisionFramework,
    CrossReference,
    ContentType,
)

from src.learning.scraping import (
    WebScraper,
    RateLimitedScraper,
    ScrapedContent,
    ScrapingError,
    ContentQuality,
)

from src.learning.kg_populator import KnowledgeGraphPopulator, create_kg_populator

__all__ = [
    # Models
    "Goal",
    "GoalStatus",
    "GoalDecomposition",
    "ApprovedSource",
    "SourceType",
    "DiscoveredResource",
    "ResourceStatus",
    "ProcessingJob",
    "JobStatus",
    "LearnedResource",
    "EvaluationSession",
    "EvaluationStatus",
    "BenchmarkQuestion",
    # Engines
    "GoalEngine",
    "GoalDecomposer",
    "SourceManager",
    "QueueManager",
    "LearningProcessor",
    "LearningEvaluator",
    # Phase 3 - Transcription
    "TranscriptionService",
    "WhisperTranscriber",
    "AudioDownloader",
    "TranscriptionResult",
    "TranscriptionError",
    "AudioSourceType",
    # Phase 3 - Extraction
    "ActionableExtractor",
    "BatchExtractor",
    "ExtractionResult",
    "ExtractionError",
    "KeyInsight",
    "ActionItem",
    "DecisionFramework",
    "CrossReference",
    "ContentType",
    # Phase 3 - Web Scraping
    "WebScraper",
    "RateLimitedScraper",
    "ScrapedContent",
    "ScrapingError",
    "ContentQuality",
    # Knowledge Graph
    "KnowledgeGraphPopulator",
    "create_kg_populator",
]
