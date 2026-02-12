"""
Vision Loader Factory for ALP
Version: 1.0
Description: Factory pattern for creating appropriate vision loaders based on config

Implements smart loader selection with hardware-aware heuristics.
Prioritizes accuracy while ensuring ALP remains usable on all hardware types.
"""

import logging
import torch
import psutil
from typing import Optional, Dict, Any, List
from enum import Enum

from .base_vision_loader import BaseVisionLoader, VisionResult, ExtractionQuality

logger = logging.getLogger(__name__)


class VisionLoaderType(Enum):
    """
    Supported vision loader types.
    """

    MARKER = "marker"
    DEEPSEEK = "deepseek"
    MINERU = "mineru"
    AUTO = "auto"  # Try DeepSeek first, fallback to MinerU then Marker


class VisionFactory:
    """
    Factory for creating vision document loaders.
    Supports multiple backends with intelligent fallback and hardware awareness.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize vision factory.

        Args:
            config: Configuration dictionary from config.yaml
        """
        self.config = config or {}
        self._loader_cache: Dict[VisionLoaderType, BaseVisionLoader] = {}

    def create_loader(self, loader_type: VisionLoaderType) -> BaseVisionLoader:
        """
        Create a specific vision loader type.

        Args:
            loader_type: VisionLoaderType to create

        Returns:
            Initialized vision loader instance

        Raises:
            ValueError: If loader type is unknown
        """
        if loader_type in self._loader_cache:
            return self._loader_cache[loader_type]

        loader_config = self.config.get(loader_type.value, {})

        if loader_type == VisionLoaderType.MARKER:
            from .marker_loader import MarkerVisionLoader

            loader = MarkerVisionLoader(config=loader_config)
        elif loader_type == VisionLoaderType.DEEPSEEK:
            from .deepseek_loader import DeepSeekVisionLoader

            loader = DeepSeekVisionLoader(config=loader_config)
        elif loader_type == VisionLoaderType.MINERU:
            from .mineru_loader import MinerUVisionLoader

            loader = MinerUVisionLoader(config=loader_config)
        else:
            raise ValueError(f"Unknown loader type: {loader_type}")

        self._loader_cache[loader_type] = loader
        return loader

    def create_auto_loader(self) -> BaseVisionLoader:
        """
        Create loader with intelligent fallback and hardware awareness.

        Priority Matrix (hardware-aware):
        +-----------------+------------------+--------------------+
        | Hardware        | Simple PDF       | Complex PDF        |
        +-----------------+------------------+--------------------+
        | GPU (>=6GB VRAM)| DeepSeek         | DeepSeek           |
        | CPU             | MinerU (accurate)| MinerU (accurate)  |
        | Low RAM (<8GB)  | PyMuPDF (fast)   | PyMuPDF (fast)     |
        +-----------------+------------------+--------------------+

        Returns:
            Selected vision loader instance
        """
        available = self.get_available_loaders()

        if not available:
            raise RuntimeError("No vision loaders available")

        # Check hardware capabilities
        has_gpu = torch.cuda.is_available()
        vram_gb = (
            torch.cuda.get_device_properties(0).total_memory / 1e9 if has_gpu else 0
        )
        ram_gb = psutil.virtual_memory().available / 1e9
        force_deepseek_cpu = (
            self.config.get("loaders", {})
            .get("deepseek", {})
            .get("force_deepseek_cpu", False)
        )

        logger.debug(
            f"Hardware check: GPU={has_gpu}, VRAM={vram_gb:.1f}GB, RAM={ram_gb:.1f}GB"
        )

        # Apply hardware heuristics
        if VisionLoaderType.DEEPSEEK in available:
            # Skip DeepSeek on CPU/low-RAM unless forced by config
            if not has_gpu or vram_gb < 6:
                if not force_deepseek_cpu:
                    logger.info(
                        "DeepSeek skipped (CPU or low VRAM <6GB). "
                        "Use force_deepseek_cpu=true to override."
                    )
                else:
                    logger.warning("DeepSeek forced to run on CPU - will be slow")

        # Try DeepSeek first if available and conditions met (GPU only)
        if VisionLoaderType.DEEPSEEK in available:
            if has_gpu and vram_gb >= 6 or force_deepseek_cpu:
                logger.info("Using DeepSeek-OCR-2 as primary loader")
                return self.create_loader(VisionLoaderType.DEEPSEEK)

        # Try MinerU next if available (best accuracy on all hardware)
        if VisionLoaderType.MINERU in available:
            logger.info("Using MinerU for high-accuracy parsing")
            return self.create_loader(VisionLoaderType.MINERU)

        # Fallback to Marker if MinerU unavailable (deprecated)
        if VisionLoaderType.MARKER in available:
            logger.warning("MinerU unavailable, falling back to Marker (deprecated)")
            return self.create_loader(VisionLoaderType.MARKER)

        # Both unavailable
        logger.warning("No advanced vision loaders available")
        return self.create_loader(available[0]) if available else None

    def get_available_loaders(self) -> List[VisionLoaderType]:
        """
        Return list of available loader types.

        Returns:
            List of available VisionLoaderType values
        """
        available = []

        try:
            if self.create_loader(VisionLoaderType.MARKER).is_available():
                available.append(VisionLoaderType.MARKER)
        except Exception as e:
            logger.debug(f"Marker loader check failed: {e}")

        try:
            if self.create_loader(VisionLoaderType.DEEPSEEK).is_available():
                available.append(VisionLoaderType.DEEPSEEK)
        except Exception as e:
            logger.debug(f"DeepSeek loader check failed: {e}")

        try:
            if self.create_loader(VisionLoaderType.MINERU).is_available():
                available.append(VisionLoaderType.MINERU)
        except Exception as e:
            logger.debug(f"MinerU loader check failed: {e}")

        return available
