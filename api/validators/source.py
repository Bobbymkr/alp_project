"""
Source Validators
Input validation for media source endpoints with SSRF protection.
"""

import os
import re
from typing import Tuple, Optional
from urllib.parse import urlparse

from api.validators.common import ValidationError


class SourceValidator:
    """Validator for media source inputs with SSRF protection."""

    ALLOWED_SCHEMES = {"http", "https"}

    YOUTUBE_PATTERNS = [
        r"^(https?://)?(www\.)?youtube\.com/watch\?v=[\w-]+",
        r"^(https?://)?(www\.)?youtu\.be/[\w-]+",
        r"^(https?://)?(m\.)?youtube\.com/watch\?v=[\w-]+",
    ]

    AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac", ".wma"}
    VIDEO_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".wmv", ".flv"}
    PDF_EXTENSIONS = {".pdf"}
    ALL_SUPPORTED_EXTENSIONS = AUDIO_EXTENSIONS | VIDEO_EXTENSIONS | PDF_EXTENSIONS

    BLOCKED_HOSTS = [
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "::1",
        "0:0:0:0:0:0:0:1",
    ]

    BLOCKED_IP_PREFIXES = [
        "10.",
        "192.168.",
        "172.16.",
        "172.17.",
        "172.18.",
        "172.19.",
        "172.20.",
        "172.21.",
        "172.22.",
        "172.23.",
        "172.24.",
        "172.25.",
        "172.26.",
        "172.27.",
        "172.28.",
        "172.29.",
        "172.30.",
        "172.31.",
        "169.254.",
        "127.",
    ]

    @classmethod
    def validate(cls, source: str) -> Tuple[bool, str, str]:
        """
        Validate a media source.

        Args:
            source: Source string (URL, file path, or YouTube URL)

        Returns:
            Tuple of (is_valid, error_message, source_type)
            source_type is one of: "youtube", "url", "audio", "video", "pdf", or ""
        """
        if not source or not source.strip():
            return False, "Source cannot be empty", ""

        source = source.strip()

        for pattern in cls.YOUTUBE_PATTERNS:
            if re.match(pattern, source, re.IGNORECASE):
                return True, "", "youtube"

        if cls._is_local_path(source):
            return cls._validate_local_file(source)

        try:
            parsed = urlparse(source)
            if parsed.scheme and parsed.netloc:
                return cls._validate_url(source, parsed)
        except Exception:
            pass

        return False, "Invalid source format. Must be a URL or local file path", ""

    @classmethod
    def _is_local_path(cls, source: str) -> bool:
        """Check if source looks like a local file path."""
        if os.path.isabs(source):
            return True
        if source.startswith("./") or source.startswith("../"):
            return True
        if ":" not in source and "/" in source:
            return True
        ext = os.path.splitext(source)[1].lower()
        if ext in cls.ALL_SUPPORTED_EXTENSIONS:
            return True
        return False

    @classmethod
    def _validate_local_file(cls, path: str) -> Tuple[bool, str, str]:
        """
        Validate a local file path.

        Args:
            path: Local file path

        Returns:
            Tuple of (is_valid, error_message, source_type)
        """
        normalized = os.path.normpath(path)

        if ".." in normalized:
            return False, "Path traversal not allowed", ""

        if "\x00" in path:
            return False, "Null bytes not allowed in path", ""

        ext = os.path.splitext(path)[1].lower()

        if ext in cls.AUDIO_EXTENSIONS:
            return True, "", "audio"
        if ext in cls.VIDEO_EXTENSIONS:
            return True, "", "video"
        if ext in cls.PDF_EXTENSIONS:
            return True, "", "pdf"

        return (
            False,
            f"Unsupported file type: {ext}. Supported: {', '.join(cls.ALL_SUPPORTED_EXTENSIONS)}",
            "",
        )

    @classmethod
    def _validate_url(cls, url: str, parsed) -> Tuple[bool, str, str]:
        """
        Validate a URL with SSRF protection.

        Args:
            url: URL string
            parsed: urlparse result

        Returns:
            Tuple of (is_valid, error_message, source_type)
        """
        scheme = parsed.scheme.lower()
        if scheme not in cls.ALLOWED_SCHEMES:
            return (
                False,
                f"URL scheme '{scheme}' not allowed. Allowed: {', '.join(cls.ALLOWED_SCHEMES)}",
                "",
            )

        hostname = parsed.netloc.split(":")[0].lower()

        for blocked in cls.BLOCKED_HOSTS:
            if hostname == blocked:
                return False, "Access to localhost is not allowed", ""

        for prefix in cls.BLOCKED_IP_PREFIXES:
            if hostname.startswith(prefix):
                return False, "Access to private IP addresses is not allowed", ""

        if cls._is_ip_address(hostname):
            if cls._is_private_ip(hostname):
                return False, "Access to private IP addresses is not allowed", ""

        return True, "", "url"

    @classmethod
    def _is_ip_address(cls, hostname: str) -> bool:
        """Check if hostname is an IP address."""
        import socket

        try:
            socket.inet_aton(hostname)
            return True
        except socket.error:
            pass

        try:
            socket.inet_pton(socket.AF_INET6, hostname)
            return True
        except socket.error:
            pass

        return False

    @classmethod
    def _is_private_ip(cls, ip: str) -> bool:
        """Check if IP address is private/internal."""
        import ipaddress

        try:
            addr = ipaddress.ip_address(ip)
            return addr.is_private or addr.is_loopback or addr.is_link_local
        except ValueError:
            return False

    @classmethod
    def validate_youtube_url(cls, url: str) -> Tuple[bool, str]:
        """
        Validate a YouTube URL.

        Args:
            url: URL to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        for pattern in cls.YOUTUBE_PATTERNS:
            if re.match(pattern, url, re.IGNORECASE):
                return True, ""

        return False, "Invalid YouTube URL format"

    @classmethod
    def get_source_type(cls, source: str) -> str:
        """
        Get the type of a source without full validation.

        Args:
            source: Source string

        Returns:
            Source type string
        """
        is_valid, _, source_type = cls.validate(source)
        return source_type if is_valid else "unknown"

    @classmethod
    def is_supported_extension(cls, extension: str) -> bool:
        """
        Check if a file extension is supported.

        Args:
            extension: File extension (with or without dot)

        Returns:
            True if supported
        """
        if not extension.startswith("."):
            extension = "." + extension

        return extension.lower() in cls.ALL_SUPPORTED_EXTENSIONS
