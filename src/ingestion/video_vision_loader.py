"""
Video Vision Loader for ALP
Extracts keyframes from a video using ffmpeg, filters duplicates with SSIM,
compiles them to a PDF, and passes them to the configured Vision Loader.
"""
import os
import tempfile
import subprocess
import logging
from typing import List, Optional
from pathlib import Path

from PIL import Image
import numpy as np
from skimage.metrics import structural_similarity as ssim

from src.ingestion.vision.vision_factory import VisionFactory, VisionLoaderType
from src.ingestion.vision.base_vision_loader import VisionResult

logger = logging.getLogger(__name__)

class VideoVisionLoader:
    """
    Extracts visually significant frames from a video and processes them
    using the system's vision models.
    """
    def __init__(self, fps: float = 1.0, ssim_threshold: float = 0.85, config: Optional[dict] = None):
        self.fps = fps
        self.ssim_threshold = ssim_threshold
        self.config = config or {}
        self.vision_loader = None
        
    def _get_vision_loader(self):
        if not self.vision_loader:
            vision_config = self.config.get("universal_ingestion", {}).get("vision", {})
            factory = VisionFactory(vision_config)
            
            primary = vision_config.get("primary_loader", "auto")
            
            try:
                if primary.lower() == "mineru":
                    self.vision_loader = factory.create_loader(VisionLoaderType.MINERU)
                elif primary.lower() == "deepseek":
                    self.vision_loader = factory.create_loader(VisionLoaderType.DEEPSEEK)
                elif primary.lower() == "marker":
                    self.vision_loader = factory.create_loader(VisionLoaderType.MARKER)
                else:
                    self.vision_loader = factory.create_auto_loader()
            except Exception as e:
                logger.warning(f"Failed to create primary vision loader '{primary}': {e}. Falling back to auto.")
                self.vision_loader = factory.create_auto_loader()
                
        return self.vision_loader

    def _extract_frames_ffmpeg(self, video_path: str, output_dir: str) -> List[str]:
        """Extract frames using ffmpeg subprocess."""
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", video_path,
            "-vf", f"fps={self.fps}",
            os.path.join(output_dir, "frame_%04d.jpg")
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to extract frames with ffmpeg: {e.stderr.decode()}")
            raise RuntimeError(f"FFmpeg failed: {e.stderr.decode()}")

        frames = sorted(Path(output_dir).glob("frame_*.jpg"))
        return [str(f) for f in frames]

    def _compute_ssim(self, img1_path: str, img2_path: str) -> float:
        """Compute SSIM between two images (fast version using resize & grayscale)."""
        try:
            i1 = Image.open(img1_path).convert('L').resize((256, 256))
            i2 = Image.open(img2_path).convert('L').resize((256, 256))
            arr1 = np.array(i1)
            arr2 = np.array(i2)
            # data_range=255 for 8-bit images
            score, _ = ssim(arr1, arr2, full=True, data_range=255)
            return score
        except Exception as e:
            logger.warning(f"Failed to compute SSIM for {img1_path} and {img2_path}: {e}")
            return 0.0

    def load_video(self, video_path: str) -> Optional[VisionResult]:
        """
        Extract unique slides from video and process with Vision Loader.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        logger.info(f"Extracting visual learning frames from {video_path}")
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # 1. Extract frames
            frames = self._extract_frames_ffmpeg(video_path, temp_dir)
            if not frames:
                logger.warning(f"No frames extracted from {video_path}")
                return None
            
            logger.info(f"Extracted {len(frames)} frames at {self.fps} fps.")

            # 2. Filter unique frames
            unique_frames = []
            last_unique = frames[0]
            unique_frames.append(last_unique)

            for i in range(1, len(frames)):
                current_frame = frames[i]
                similarity = self._compute_ssim(last_unique, current_frame)
                
                if similarity < self.ssim_threshold:
                    unique_frames.append(current_frame)
                    last_unique = current_frame
                
                # Delete redundant frame immediately to save disk/memory
                if current_frame != last_unique:
                    try:
                        os.remove(current_frame)
                    except Exception:
                        pass
            
            logger.info(f"Filtered to {len(unique_frames)} unique visual slides.")
            if not unique_frames:
                return None

            # 3. Compile to single PDF
            pdf_path = os.path.join(temp_dir, "video_slides.pdf")
            images = [Image.open(f).convert('RGB') for f in unique_frames]
            
            if images:
                images[0].save(pdf_path, save_all=True, append_images=images[1:], resolution=100.0)
                
            for img in images:
                img.close()

            # 4. Process with Vision Loader
            loader = self._get_vision_loader()
            if not loader:
                logger.error("No valid vision loader available for visual learning.")
                return None
            
            logger.info(f"Passing {len(unique_frames)} slides to {loader.get_name()}")
            result = loader.load_document(pdf_path)
            
            # 5. Clean up result metadata to reflect it's from a video
            result.metadata["source_type"] = "video_slides"
            result.metadata["original_video"] = os.path.basename(video_path)
            result.metadata["frames_analyzed"] = len(unique_frames)
            
            return result
