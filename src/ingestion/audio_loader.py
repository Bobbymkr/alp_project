"""
Audio Loader Module for ALP - "The Ears" Upgrade
Version: 1.0
Description: YouTube video and audio file transcription using Whisper
Converts any audio/video source into text for RAG processing
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import hashlib
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from src.runtime_policy import require_local_url

logger = logging.getLogger(__name__)

# Try to import yt-dlp for YouTube downloading
try:
    import yt_dlp

    YTDLP_AVAILABLE = True
except ImportError:
    YTDLP_AVAILABLE = False
    logger.warning("yt-dlp not available. YouTube downloads will not work.")

# Try to import Whisper for transcription
try:
    import whisper

    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("openai-whisper not available. Audio transcription will not work.")


class AudioVideoLoader:
    """
    Audio and video loader that transcribes content to text.

    Supports:
    - YouTube URLs (downloads audio only)
    - Direct video URLs (mp4, webm, etc.)
    - Local audio files (mp3, wav, m4a, etc.)
    - Local video files (mp4, avi, mkv, etc.)

    Uses OpenAI Whisper for transcription, which runs locally
    and provides high-quality speech-to-text conversion.
    """

    # Supported audio/video file extensions
    SUPPORTED_AUDIO = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"}
    SUPPORTED_VIDEO = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv"}

    # YouTube domain patterns
    YOUTUBE_PATTERNS = [
        r"youtube\.com/watch\?",
        r"youtu\.be/",
        r"youtube\.com/shorts/",
        r"youtube\.com/embed/",
    ]

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Audio/Video Loader.

        Args:
            config: Configuration dictionary with audio settings
        """
        self.config = config or {}
        self.whisper_model = None
        self._model_loaded = False

        # Configuration options
        self.model_size = self.config.get("whisper_model", "base")
        self.download_dir = self.config.get("download_dir", tempfile.gettempdir())
        self.keep_downloads = self.config.get("keep_downloads", False)
        self.language = self.config.get("language", None)  # Auto-detect if None
        self.task = self.config.get("task", "transcribe")  # or "translate"

        # Create download directory if it doesn't exist
        os.makedirs(self.download_dir, exist_ok=True)

        logger.info(f"AudioVideoLoader initialized with model: {self.model_size}")

    def _load_whisper_model(self) -> bool:
        """
        Load Whisper model on first use (lazy loading).

        Returns:
            True if model loaded successfully, False otherwise
        """
        if self._model_loaded:
            return True

        if not WHISPER_AVAILABLE:
            logger.error("Cannot load Whisper - openai-whisper not installed")
            return False

        try:
            logger.info(f"Loading Whisper model '{self.model_size}'...")
            self.whisper_model = whisper.load_model(self.model_size)
            self._model_loaded = True
            logger.info(f"Whisper model '{self.model_size}' loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            return False

    def process(self, source: str) -> Dict[str, Any]:
        """
        Process an audio/video source and return transcription.

        Args:
            source: URL (YouTube or direct) or local file path

        Returns:
            Dictionary containing:
                - text: Full transcription text
                - segments: List of timestamped segments
                - language: Detected language
                - duration: Audio duration in seconds
                - source: Original source identifier
                - source_type: Type of source (youtube, url, file)

        Raises:
            ValueError: If source is invalid or unsupported
            RuntimeError: If processing fails
        """
        if not source or not isinstance(source, str):
            raise ValueError("Source must be a non-empty string")

        logger.info(f"Processing audio/video source: {source}")

        # Determine source type
        source_type = self._detect_source_type(source)
        if source_type in {"youtube", "url"}:
            require_local_url(self.config, source, "Remote audio/video ingestion")

        # Get audio file
        if source_type == "youtube":
            audio_file = self._download_youtube(source)
        elif source_type in ["url", "file"]:
            if not os.path.exists(source):
                raise FileNotFoundError(f"File not found: {source}")
            audio_file = source
        else:
            raise ValueError(f"Unsupported source type: {source_type}")

        # Transcribe
        try:
            result = self._transcribe(audio_file, source)
            result["source"] = source
            result["source_type"] = source_type

            # Cleanup downloaded file if not keeping
            if source_type == "youtube" and not self.keep_downloads:
                try:
                    if os.path.exists(audio_file) and audio_file != source:
                        os.remove(audio_file)
                        logger.debug(f"Cleaned up downloaded file: {audio_file}")
                except Exception as e:
                    logger.warning(f"Failed to cleanup file: {e}")

            return result

        except Exception:
            # Cleanup on error
            if source_type == "youtube" and not self.keep_downloads:
                try:
                    if os.path.exists(audio_file) and audio_file != source:
                        os.remove(audio_file)
                except Exception:
                    pass
            raise

    def _detect_source_type(self, source: str) -> str:
        """
        Detect the type of source.

        Args:
            source: URL or file path

        Returns:
            Source type: "youtube", "url", or "file"
        """
        # Check if it's a URL
        parsed = urlparse(source)
        is_url = bool(parsed.scheme and parsed.netloc)

        if is_url:
            # Check for YouTube
            for pattern in self.YOUTUBE_PATTERNS:
                if re.search(pattern, source):
                    return "youtube"
            return "url"

        # Check if it's a file
        if os.path.exists(source):
            return "file"

        # Assume URL if it looks like one but urllib didn't parse it
        if source.startswith(("http://", "https://")):
            return "url"

        raise ValueError(f"Cannot determine source type for: {source}")

    def _download_youtube(self, url: str) -> str:
        """
        Download audio from YouTube video.

        Args:
            url: YouTube video URL

        Returns:
            Path to downloaded audio file
        """
        if not YTDLP_AVAILABLE:
            raise RuntimeError("yt-dlp not installed. Cannot download YouTube videos.")

        logger.info(f"Downloading YouTube audio: {url}")

        try:
            # Create unique filename based on URL hash
            url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
            output_template = os.path.join(self.download_dir, f"yt_{url_hash}.%(ext)s")

            # yt-dlp options - download best audio only
            ydl_opts = {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
                "outtmpl": output_template,
                "quiet": True,
                "no_warnings": True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "Unknown")
                duration = info.get("duration", 0)

                logger.info(f"Downloaded: '{title}' ({duration}s)")

            # Return path to downloaded file
            downloaded_file = output_template % {"ext": "mp3"}

            if not os.path.exists(downloaded_file):
                raise RuntimeError("Download failed - file not created")

            return downloaded_file

        except Exception as e:
            logger.error(f"YouTube download failed: {e}")
            raise RuntimeError(f"Failed to download YouTube video: {e}") from e

    def _transcribe(self, audio_file: str, source: str) -> Dict[str, Any]:
        """
        Transcribe audio file using Whisper with 5-minute segmentation.

        Segments transcript into 5-minute blocks for PageIndex hierarchical retrieval.
        Each 5-minute block becomes a "parent" document in the hierarchical index.

        Args:
            audio_file: Path to audio file
            source: Original source identifier (for metadata)

        Returns:
            Dictionary with transcription results and segmented blocks
        """
        if not self._load_whisper_model():
            raise RuntimeError("Failed to load Whisper model")

        logger.info(f"Transcribing: {audio_file}")

        try:
            # Run transcription
            result = self.whisper_model.transcribe(
                audio_file,
                language=self.language,
                task=self.task,
                verbose=False,
            )

            # Extract segments with timestamps
            segments = []
            for segment in result.get("segments", []):
                seg_info = {
                    "start": segment.get("start", 0),
                    "end": segment.get("end", 0),
                    "text": segment.get("text", "").strip(),
                }
                segments.append(seg_info)

            # Segment into 5-minute blocks for PageIndex
            segment_blocks = self._create_segment_blocks(segments, source)

            # Create formatted full text with timestamps
            formatted_parts = ["# Audio Transcription\n\n"]

            # Add metadata
            formatted_parts.append(f"**Source:** {source}\n")
            formatted_parts.append(
                f"**Language:** {result.get('language', 'unknown')}\n"
            )
            formatted_parts.append(
                f"**Duration:** {result.get('duration', 0):.1f} seconds\n"
            )
            formatted_parts.append(
                f"**Segments:** {len(segment_blocks)} 5-minute blocks\n"
            )
            formatted_parts.append("---\n\n")

            # Add timestamped segments
            for seg in segments:
                start_time = self._format_timestamp(seg["start"])
                end_time = self._format_timestamp(seg["end"])
                formatted_parts.append(f"[{start_time} - {end_time}] {seg['text']}\n\n")

            full_text = "".join(formatted_parts)

            logger.info(
                f"Transcription complete: {len(segments)} segments, "
                f"{len(segment_blocks)} 5-minute blocks, {len(full_text)} chars"
            )

            return {
                "text": full_text,
                "segments": segments,
                "segment_blocks": segment_blocks,
                "language": result.get("language"),
                "duration": result.get("duration"),
            }

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise RuntimeError(f"Failed to transcribe audio: {e}") from e

    def _create_segment_blocks(
        self, segments: list, source: str, block_duration: int = 300
    ) -> list:
        """
        Group transcript segments into fixed-duration blocks for PageIndex.

        Creates 5-minute (300 second) segments that serve as "parents" in the
        hierarchical retrieval system. Each block represents a semantic unit
        (typically one topic or sub-topic in a video).

        Args:
            segments: List of transcript segments with timestamps
            source: Source identifier for metadata
            block_duration: Duration of each block in seconds (default: 300 = 5 minutes)

        Returns:
            List of segment blocks with:
            - block_id: Unique identifier (e.g., "video_123_segment_0")
            - start_time: Block start time in seconds
            - end_time: Block end time in seconds
            - text: Combined text of all segments in block
            - segments: Original segments in this block
        """
        import re

        if not segments:
            return []

        # Extract video ID from source for naming
        video_id = "unknown"
        if "youtube" in source.lower():
            # Extract video ID from YouTube URL
            patterns = [
                r"(?:v=|/)([0-9A-Za-z_-]{11}).*",
                r"youtu\.be/([0-9A-Za-z_-]{11})",
            ]
            for pattern in patterns:
                match = re.search(pattern, source)
                if match:
                    video_id = match.group(1)
                    break
        else:
            # Use hash of source for non-YouTube sources
            video_id = hashlib.md5(source.encode()).hexdigest()[:8]

        blocks = []
        current_block_segments = []
        current_block_start = 0
        block_index = 0

        for segment in segments:
            segment_start = segment.get("start", 0)

            # Check if we should start a new block
            if (
                segment_start >= current_block_start + block_duration
                and current_block_segments
            ):
                # Finalize current block
                block_text = " ".join([s["text"] for s in current_block_segments])
                block_end = current_block_segments[-1].get(
                    "end", current_block_start + block_duration
                )

                blocks.append(
                    {
                        "block_id": f"{video_id}_segment_{block_index}",
                        "video_id": video_id,
                        "segment_start_minute": block_index * 5,  # 5-minute intervals
                        "start_time": current_block_start,
                        "end_time": block_end,
                        "text": block_text,
                        "segments": current_block_segments.copy(),
                    }
                )

                # Start new block
                block_index += 1
                current_block_start = segment_start
                current_block_segments = []

            current_block_segments.append(segment)

        # Don't forget the last block
        if current_block_segments:
            block_text = " ".join([s["text"] for s in current_block_segments])
            block_end = current_block_segments[-1].get(
                "end", current_block_start + block_duration
            )

            blocks.append(
                {
                    "block_id": f"{video_id}_segment_{block_index}",
                    "video_id": video_id,
                    "segment_start_minute": block_index * 5,
                    "start_time": current_block_start,
                    "end_time": block_end,
                    "text": block_text,
                    "segments": current_block_segments.copy(),
                }
            )

        logger.info(
            f"Created {len(blocks)} segment blocks from {len(segments)} segments"
        )
        return blocks

    def _format_timestamp(self, seconds: float) -> str:
        """
        Format seconds as HH:MM:SS or MM:SS.

        Args:
            seconds: Time in seconds

        Returns:
            Formatted timestamp string
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    def is_available(self) -> bool:
        """
        Check if audio loading is available.

        Returns:
            True if Whisper is available and models can be loaded
        """
        return WHISPER_AVAILABLE and self._load_whisper_model()

    def supports_source(self, source: str) -> bool:
        """
        Check if a source is supported.

        Args:
            source: URL or file path to check

        Returns:
            True if the source can be processed
        """
        try:
            source_type = self._detect_source_type(source)

            if source_type == "youtube":
                return YTDLP_AVAILABLE

            if source_type == "file":
                ext = Path(source).suffix.lower()
                return ext in self.SUPPORTED_AUDIO or ext in self.SUPPORTED_VIDEO

            if source_type == "url":
                return True  # Assume direct URLs are supported

            return False

        except ValueError:
            return False


def create_audio_loader(config: Optional[Dict[str, Any]] = None) -> AudioVideoLoader:
    """
    Factory function to create an AudioVideoLoader instance.

    Args:
        config: Configuration dictionary

    Returns:
        AudioVideoLoader instance
    """
    return AudioVideoLoader(config)
