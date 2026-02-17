"""
ALP Multi-Perspective Intelligence System
Version: 1.0

This module provides multi-perspective analysis capabilities:
- Perspective extraction (pro/con/neutral classification)
- Statistical confidence scoring
- Conflict detection between opposing viewpoints
- Domain management for active learning

Key Components:
- PerspectiveMetadata: Lightweight metadata for ChromaDB integration
- PerspectiveExtractor: LLM-based classification using existing infrastructure
- ConfidenceCalculator: Purely statistical confidence scoring
- ConflictDetector: Semantic clustering + LLM contradiction verification
- DomainRegistry: YAML-based domain configuration management
- PerspectivePipelineIntegration: Integration with ingestion pipeline

Usage:
    from src.perspective import PerspectiveExtractor, ConfidenceCalculator

    extractor = PerspectiveExtractor(chat_engine)
    perspectives = await extractor.extract_batch(chunks)

    calculator = ConfidenceCalculator()
    confidence = calculator.calculate(vector_sim, source_type, ...)
"""

from src.perspective.models import (
    PerspectiveMetadata,
    SourceAuthority,
    ConflictCluster,
    DomainConfig,
    DomainSource,
    PerspectiveType,
    StanceType,
    ExtractionResult,
    MultiPerspectiveResponse,
)
from src.perspective.extractor import PerspectiveExtractor, create_extractor
from src.perspective.confidence import (
    ConfidenceCalculator,
    create_confidence_calculator,
)
from src.perspective.conflict import ConflictDetector, create_conflict_detector
from src.perspective.domain import DomainRegistry, create_domain_registry
from src.perspective.integration import (
    PerspectivePipelineIntegration,
    create_perspective_integration,
)

__all__ = [
    "PerspectiveMetadata",
    "SourceAuthority",
    "ConflictCluster",
    "DomainConfig",
    "DomainSource",
    "PerspectiveType",
    "StanceType",
    "ExtractionResult",
    "MultiPerspectiveResponse",
    "PerspectiveExtractor",
    "ConfidenceCalculator",
    "ConflictDetector",
    "DomainRegistry",
    "PerspectivePipelineIntegration",
    "create_extractor",
    "create_confidence_calculator",
    "create_conflict_detector",
    "create_domain_registry",
    "create_perspective_integration",
]

__version__ = "1.0.0"
