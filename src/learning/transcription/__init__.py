"""
Transcription Module - Audio/Video Transcription for Learning Resources

This module provides Whisper-based transcription for:
- YouTube videos
- Podcast episodes
- Local audio/video files

Integrates with the learning processor pipeline.

Usage:
    from src.learning.transcription import TranscriptionService

    service = TranscriptionService(config)
    transcript = await service.transcribe_url("https://youtube.com/...", "youtube")
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

try:
    import yt_dlp

    YT_DLP_AVAILABLE = True
except ImportError:
    YT_DLP_AVAILABLE = False
    yt_dlp = None

logger = logging.getLogger(__name__)


class TranscriptionError(Exception):
    """Raised when transcription fails."""

    pass


class SourceType(Enum):
    """Types of sources that can be transcribed."""

    YOUTUBE = "youtube"
    PODCAST = "podcast"
    AUDIO_FILE = "audio_file"
    VIDEO_FILE = "video_file"


@dataclass
class TranscriptSegment:
    """A segment of the transcript with timing."""

    start: float
    end: float
    text: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text,
        }


@dataclass
class TranscriptionResult:
    """Result of a transcription operation."""

    full_text: str
    segments: List[TranscriptSegment]
    language: Optional[str]
    duration: float
    model_used: str
    source_url: str
    source_type: SourceType

    def to_dict(self) -> Dict[str, Any]:
        return {
            "full_text": self.full_text,
            "segments": [s.to_dict() for s in self.segments],
            "language": self.language,
            "duration": self.duration,
            "model_used": self.model_used,
            "source_url": self.source_url,
            "source_type": self.source_type.value,
        }


class WhisperTranscriber:
    """
    Whisper-based transcription service.

    Supports:
    - Multiple model sizes (tiny, base, small, medium, large)
    - Timestamped segments
    - Multiple audio sources
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Whisper transcriber.

        Args:
            config: Configuration dict with keys:
                - model_size: whisper model size (default: base)
                - language: target language or None for auto-detect
                - task: transcribe or translate
                - device: cuda or cpu
                - download_dir: temp directory for downloads
        """
        self.config = config or {}
        self.model_size = self.config.get("whisper_model", "base")
        self.language = self.config.get("language")
        self.task = self.config.get("task", "transcribe")
        self.device = self.config.get("device", "cpu")
        self.download_dir = Path(self.config.get("download_dir", "./data/temp_audio"))
        self.download_dir.mkdir(parents=True, exist_ok=True)

        self._model = None
        self._whisper_available = None

    def _check_whisper_available(self) -> bool:
        """Check if Whisper is available."""
        if self._whisper_available is None:
            try:
                import whisper

                self._whisper_available = True
            except ImportError:
                self._whisper_available = False
                logger.warning(
                    "openai-whisper not installed. Transcription will not work."
                )
        return self._whisper_available

    def _load_model(self):
        """Load Whisper model."""
        if not self._check_whisper_available():
            raise TranscriptionError("Whisper not available. Install openai-whisper.")

        if self._model is None:
            import whisper

            logger.info(f"Loading Whisper model: {self.model_size}")
            self._model = whisper.load_model(self.model_size, device=self.device)
            logger.info("Whisper model loaded successfully")

        return self._model

    async def transcribe(
        self,
        audio_path: str,
        source_url: str,
        source_type: SourceType,
        include_timestamps: bool = True,
    ) -> TranscriptionResult:
        """
        Transcribe an audio file.

        Args:
            audio_path: Path to audio file
            source_url: Original URL (for metadata)
            source_type: Type of source
            include_timestamps: Include timestamp segments

        Returns:
            TranscriptionResult
        """
        if not self._check_whisper_available():
            raise TranscriptionError("Whisper not available")

        model = self._load_model()

        # Prepare options
        options = {
            "task": self.task,
            "verbose": False,
        }

        if self.language:
            options["language"] = self.language

        # Run transcription
        logger.info(f"Transcribing: {audio_path}")
        result = model.transcribe(audio_path, **options)

        # Parse segments
        segments = []
        if include_timestamps and "segments" in result:
            for seg in result["segments"]:
                segments.append(
                    TranscriptSegment(
                        start=seg.get("start", 0),
                        end=seg.get("end", 0),
                        text=seg.get("text", "").strip(),
                    )
                )

        return TranscriptionResult(
            full_text=result.get("text", ""),
            segments=segments,
            language=result.get("language"),
            duration=result.get("duration", 0),
            model_used=self.model_size,
            source_url=source_url,
            source_type=source_type,
        )


class AudioDownloader:
    """
    Downloads audio from various sources.

    Supports:
    - YouTube videos
    - Podcast RSS feeds
    - Direct audio URLs
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize audio downloader.

        Args:
            config: Configuration dict
        """
        self.config = config or {}
        self.download_dir = Path(self.config.get("download_dir", "./data/temp_audio"))
        self.download_dir.mkdir(parents=True, exist_ok=True)

        self.audio_quality = self.config.get("youtube_audio_quality", 192)
        self.max_duration = self.config.get("max_duration_seconds", 7200)
        self.keep_downloads = self.config.get("keep_downloads", False)

    def _get_source_type(self, url: str) -> SourceType:
        """Determine source type from URL."""
        url_lower = url.lower()

        if "youtube.com" in url_lower or "youtu.be" in url_lower:
            return SourceType.YOUTUBE
        elif url_lower.endswith((".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg")):
            return SourceType.AUDIO_FILE
        elif url_lower.endswith((".mp4", ".avi", ".mkv", ".mov", ".webm")):
            return SourceType.VIDEO_FILE
        else:
            # Assume podcast or direct audio
            return SourceType.PODCAST

    async def download(
        self,
        url: str,
        source_type: Optional[SourceType] = None,
    ) -> str:
        """
        Download audio from URL.

        Args:
            url: URL to download
            source_type: Optional source type override

        Returns:
            Path to downloaded audio file
        """
        if source_type is None:
            source_type = self._get_source_type(url)

        if source_type == SourceType.YOUTUBE:
            return await self._download_youtube(url)
        else:
            return await self._download_direct(url)

    async def _download_youtube(self, url: str) -> str:
        """Download audio from YouTube."""
        if not YT_DLP_AVAILABLE:
            raise TranscriptionError(
                "yt-dlp not installed. Install with: pip install yt-dlp"
            )

        logger.info(f"Downloading YouTube audio: {url}")

        output_template = str(self.download_dir / "%(id)s.%(ext)s")

        ydl_opts = {
            "format": f"bestaudio/best",
            "outtmpl": output_template,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": str(self.audio_quality),
                }
            ],
            "max_duration": self.max_duration,
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                video_id = info.get("id", "unknown")
                audio_path = self.download_dir / f"{video_id}.mp3"

                if not audio_path.exists():
                    # Try other extensions
                    for ext in ["m4a", "wav", "webm"]:
                        alt_path = self.download_dir / f"{video_id}.{ext}"
                        if alt_path.exists():
                            audio_path = alt_path
                            break

                logger.info(f"Downloaded: {audio_path}")
                return str(audio_path)

        except Exception as e:
            raise TranscriptionError(f"YouTube download failed: {e}") from e

    async def _download_direct(self, url: str) -> str:
        """Download audio from direct URL."""
        import requests

        logger.info(f"Downloading audio: {url}")

        # Generate filename
        filename = os.path.basename(url.split("?")[0])
        if not filename:
            filename = f"audio_{hash(url)}.mp3"

        output_path = self.download_dir / filename

        try:
            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()

            with open(output_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Downloaded: {output_path}")
            return str(output_path)

        except Exception as e:
            raise TranscriptionError(f"Download failed: {e}") from e

    def cleanup(self, filepath: str):
        """Delete downloaded file."""
        if not self.keep_downloads:
            try:
                if os.path.exists(filepath):
                    os.remove(filepath)
                    logger.debug(f"Cleaned up: {filepath}")
            except Exception as e:
                logger.warning(f"Failed to cleanup {filepath}: {e}")


class TranscriptionService:
    """
    Complete transcription service combining download and transcription.

    This is the main entry point for the transcription module.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize transcription service.

        Args:
            config: Configuration dict
        """
        self.config = config or {}

        # Get audio config from universal_ingestion section
        audio_config = self.config.get("universal_ingestion", {}).get("audio", {})

        # Merge with top-level config
        self._merged_config = {**audio_config, **self.config}

        self.transcriber = WhisperTranscriber(self._merged_config)
        self.downloader = AudioDownloader(self._merged_config)

    async def transcribe_url(
        self,
        url: str,
        source_type_str: Optional[str] = None,
    ) -> TranscriptionResult:
        """
        Transcribe content from a URL.

        Args:
            url: URL to transcribe (YouTube, podcast, direct audio)
            source_type_str: Optional source type string

        Returns:
            TranscriptionResult
        """
        # Determine source type
        if source_type_str:
            try:
                source_type = SourceType(source_type_str.lower())
            except ValueError:
                source_type = self.downloader._get_source_type(url)
        else:
            source_type = self.downloader._get_source_type(url)

        audio_path = None
        try:
            # Download audio
            audio_path = await self.downloader.download(url, source_type)

            # Transcribe
            result = await self.transcriber.transcribe(
                audio_path=audio_path,
                source_url=url,
                source_type=source_type,
            )

            return result

        finally:
            # Cleanup
            if audio_path and not self._merged_config.get("keep_downloads", False):
                self.downloader.cleanup(audio_path)

    async def transcribe_file(
        self,
        filepath: str,
        source_url: str = "",
    ) -> TranscriptionResult:
        """
        Transcribe a local audio/video file.

        Args:
            filepath: Path to audio/video file
            source_url: Original URL or identifier

        Returns:
            TranscriptionResult
        """
        source_type = SourceType.AUDIO_FILE
        if filepath.lower().endswith((".mp4", ".avi", ".mkv", ".mov", ".webm")):
            source_type = SourceType.VIDEO_FILE

        return await self.transcriber.transcribe(
            audio_path=filepath,
            source_url=source_url or filepath,
            source_type=source_type,
        )

    def is_available(self) -> bool:
        """Check if transcription is available."""
        return self.transcriber._check_whisper_available()

    async def get_supported_languages(self) -> List[Dict[str, str]]:
        """Get list of supported languages."""
        if not self.is_available():
            return []

        # Whisper supports many languages
        return [
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish"},
            {"code": "fr", "name": "French"},
            {"code": "de", "name": "German"},
            {"code": "it", "name": "Italian"},
            {"code": "pt", "name": "Portuguese"},
            {"code": "ru", "name": "Russian"},
            {"code": "ja", "name": "Japanese"},
            {"code": "ko", "name": "Korean"},
            {"code": "zh", "name": "Chinese"},
        ]
