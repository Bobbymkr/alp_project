"""
ALP Vision Module
Version: 1.0
Description: Vision document loading system with multiple backends

Provides flexible vision document loading with:
- Marker-PDF for layout-preserving conversion
- DeepSeek-OCR-2 for complex document reasoning
- Factory pattern for smart loader selection
- Hardware-aware heuristics

Maintains compatibility with existing ALP ingestion pipeline
"""

from .base_vision_loader import BaseVisionLoader, VisionResult, ExtractionQuality

from .marker_loader import MarkerVisionLoader, MARKER_AVAILABLE, PYMUPDF_AVAILABLE

from .deepseek_loader import DeepSeekVisionLoader, DEEPSEEK_MODEL_NAME

from .mineru_loader import MinerUVisionLoader, MINERU_AVAILABLE

from .vision_factory import VisionFactory, VisionLoaderType

__all__ = [
    # Base classes
    "BaseVisionLoader",
    "VisionResult",
    "ExtractionQuality",
    # Loaders
    "MarkerVisionLoader",
    "DeepSeekVisionLoader",
    "MinerUVisionLoader",
    # Factory
    "VisionFactory",
    "VisionLoaderType",
    # Constants
    "MARKER_AVAILABLE",
    "PYMUPDF_AVAILABLE",
    "DEEPSEEK_MODEL_NAME",
    "MINERU_AVAILABLE",
]
