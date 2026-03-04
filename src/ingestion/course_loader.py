"""
Course Loader for ALP
Handles ingestion of structured courses from YouTube Playlists, Coursera, and Local ZIPs.
Orchestrates downloading videos and passing them to both AudioLoader and VideoVisionLoader.
"""
import os
import zipfile
import tempfile
import subprocess
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

import shutil

from src.ingestion.audio_loader import AudioVideoLoader
from src.ingestion.video_vision_loader import VideoVisionLoader

logger = logging.getLogger(__name__)

def ensure_ffmpeg_in_path():
    """Ensure ffmpeg is available in system PATH, searching winget default locations if needed."""
    if shutil.which("ffmpeg") is None:
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            winget_path = os.path.join(local_app_data, "Microsoft", "WinGet", "Packages")
            if os.path.exists(winget_path):
                for root, _, files in os.walk(winget_path):
                    if "ffmpeg.exe" in files:
                        logger.info(f"Found ffmpeg.exe at {root}. Adding to PATH.")
                        os.environ["PATH"] = root + os.pathsep + os.environ.get("PATH", "")
                        return
        logger.warning("Could not find ffmpeg in standard or winget paths. Downstream processes may fail.")

class CourseLoader:
    """
    Downloads and processes structured courses (playlists, coursera, zip).
    Extracts both audio transcripts and visual slides, yielding structured blocks.
    """
    def __init__(self, config: Optional[dict] = None):
        ensure_ffmpeg_in_path()
        self.config = config or {}
        self.audio_loader = AudioVideoLoader(config=self.config)
        self.vision_loader = VideoVisionLoader(config=self.config)

    def _process_video_file(self, video_path: str, course_metadata: dict) -> List[Dict[str, Any]]:
        """Process a single video file for both audio and vision."""
        results = []
        
        # 1. Process Visuals
        try:
            vision_result = self.vision_loader.load_video(video_path)
            if vision_result:
                block = {
                    "text": vision_result.text,
                    "metadata": {
                        **course_metadata,
                        "source": video_path,
                        "source_type": "course_video_visuals",
                        "confidence": vision_result.confidence
                    }
                }
                results.append(block)
        except Exception as e:
            logger.error(f"Vision processing failed for {video_path}: {e}")
            
        # 2. Process Audio (Transcript)
        try:
            audio_result = self.audio_loader.process(video_path)
            for seg_block in audio_result.get("segment_blocks", []):
                block = {
                    "text": seg_block.get("text", ""),
                    "metadata": {
                        **course_metadata,
                        "source": video_path,
                        "source_type": "course_video_audio",
                        "start_time": seg_block.get("start_time"),
                        "end_time": seg_block.get("end_time"),
                    }
                }
                results.append(block)
        except Exception as e:
            logger.error(f"Audio processing failed for {video_path}: {e}")

        return results

    def ingest_zip(self, zip_path: str, course_name: str) -> List[Dict[str, Any]]:
        """Ingest course from a local ZIP file."""
        all_blocks = []
        with tempfile.TemporaryDirectory() as extract_dir:
            logger.info(f"Extracting ZIP course to {extract_dir}")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                
            for root, _, files in os.walk(extract_dir):
                # Sort files to maintain course order
                for file in sorted(files):
                    if file.lower().endswith(('.mp4', '.mkv', '.avi', '.webm')):
                        video_path = os.path.join(root, file)
                        module_name = os.path.basename(root)
                        if module_name == os.path.basename(extract_dir):
                            module_name = "General Module"
                            
                        metadata = {
                            "collection_id": course_name,
                            "course_name": course_name,
                            "module_name": module_name,
                            "video_name": file
                        }
                        
                        logger.info(f"Processing course video from ZIP: {module_name}/{file}")
                        all_blocks.extend(self._process_video_file(video_path, metadata))
                        
        return all_blocks

    def ingest_coursera(self, course_slug: str, cookies_path: str) -> List[Dict[str, Any]]:
        """Ingest a coursera course using coursera-dl."""
        all_blocks = []
        with tempfile.TemporaryDirectory() as dl_dir:
            logger.info(f"Downloading Coursera course {course_slug}...")
            cmd = [
                "coursera-dl",
                "-c", cookies_path,
                "--path", dl_dir,
                course_slug
            ]
            try:
                subprocess.run(cmd, check=True, capture_output=True)
            except subprocess.CalledProcessError as e:
                logger.error(f"coursera-dl failed: {e.stderr.decode()}")
                raise RuntimeError(f"Failed to download Coursera course: {e.stderr.decode()}")
                
            course_dir = os.path.join(dl_dir, course_slug)
            for root, _, files in os.walk(course_dir):
                for file in sorted(files):
                     if file.lower().endswith(('.mp4', '.mkv', '.avi', '.webm')):
                        video_path = os.path.join(root, file)
                        module_name = os.path.basename(root)
                        metadata = {
                            "collection_id": course_slug,
                            "course_name": course_slug,
                            "module_name": module_name,
                            "video_name": file
                        }
                        logger.info(f"Processing Coursera video: {module_name}/{file}")
                        all_blocks.extend(self._process_video_file(video_path, metadata))
        return all_blocks

    def ingest_youtube_playlist(self, playlist_url: str) -> List[Dict[str, Any]]:
        """Ingest YouTube playlist using yt-dlp."""
        all_blocks = []
        with tempfile.TemporaryDirectory() as dl_dir:
            logger.info(f"Downloading YouTube Playlist...")
            cmd = [
                "yt-dlp",
                "-f", "bestvideo[height<=720]+bestaudio/best[height<=720]",
                "-o", os.path.join(dl_dir, "%(playlist_title)s", "%(playlist_index)s - %(title)s.%(ext)s"),
                "--yes-playlist",
                playlist_url
            ]
            try:
                subprocess.run(cmd, check=True, capture_output=True)
            except subprocess.CalledProcessError as e:
                logger.error(f"yt-dlp failed: {e.stderr.decode()}")
                raise RuntimeError(f"Failed to download YouTube playlist: {e.stderr.decode()}")
                
            # Assume root directory inside dl_dir is the playlist title
            for root, _, files in os.walk(dl_dir):
                for file in sorted(files):
                    if file.lower().endswith(('.mp4', '.mkv', '.webm')):
                        video_path = os.path.join(root, file)
                        course_name = os.path.basename(root)
                        if course_name == os.path.basename(dl_dir):
                            course_name = "YouTube Playlist"
                        
                        metadata = {
                            "collection_id": course_name,
                            "course_name": course_name,
                            "module_name": "Playlist",
                            "video_name": file
                        }
                        logger.info(f"Processing YouTube Playlist video: {file}")
                        all_blocks.extend(self._process_video_file(video_path, metadata))
        return all_blocks
