"""
Upload Validators
Input validation for file upload endpoints.
"""

import os
from typing import Tuple

from fastapi import UploadFile

from api.validators.common import ValidationError


class UploadValidator:
    """Validator for file upload payloads."""

    MAX_FILE_SIZE = 100 * 1024 * 1024
    ALLOWED_EXTENSIONS = {".pdf"}
    ALLOWED_MIME_TYPES = {"application/pdf"}
    PDF_MAGIC_NUMBER = b"%PDF"
    MAX_FILENAME_LENGTH = 255

    DANGEROUS_CHARS = [
        "../",
        "..\\",
        "..",
        "<",
        ">",
        ":",
        '"',
        "|",
        "?",
        "*",
        "\x00",
    ]

    @classmethod
    async def validate_file(cls, file: UploadFile) -> Tuple[bool, str, str]:
        """
        Validate an uploaded file.

        Args:
            file: FastAPI UploadFile object

        Returns:
            Tuple of (is_valid, error_message, safe_filename)
        """
        if not file:
            return False, "No file provided", ""

        if not file.filename:
            return False, "No filename provided", ""

        safe_filename = cls._sanitize_filename(file.filename)

        ext = os.path.splitext(safe_filename)[1].lower()
        if ext not in cls.ALLOWED_EXTENSIONS:
            return (
                False,
                f"File extension '{ext}' not allowed. Allowed: {', '.join(cls.ALLOWED_EXTENSIONS)}",
                "",
            )

        content_type = file.content_type or ""
        if content_type and content_type not in cls.ALLOWED_MIME_TYPES:
            return (
                False,
                f"Content type '{content_type}' not allowed. Allowed: {', '.join(cls.ALLOWED_MIME_TYPES)}",
                "",
            )

        try:
            content = await file.read()
            await file.seek(0)
        except Exception as e:
            return False, f"Failed to read file: {str(e)}", ""

        if len(content) == 0:
            return False, "Empty file not allowed", ""

        if len(content) > cls.MAX_FILE_SIZE:
            max_mb = cls.MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File size exceeds maximum of {max_mb:.0f}MB", ""

        if not content.startswith(cls.PDF_MAGIC_NUMBER):
            return False, "File is not a valid PDF (invalid magic number)", ""

        return True, "", safe_filename

    @classmethod
    def _sanitize_filename(cls, filename: str) -> str:
        """
        Sanitize a filename to prevent path traversal and other attacks.

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        filename = os.path.basename(filename)

        for char in cls.DANGEROUS_CHARS:
            filename = filename.replace(char, "_")

        filename = "".join(c for c in filename if c.isprintable())

        if len(filename) > cls.MAX_FILENAME_LENGTH:
            name, ext = os.path.splitext(filename)
            max_name_length = cls.MAX_FILENAME_LENGTH - len(ext)
            filename = name[:max_name_length] + ext

        if not filename or filename.startswith("."):
            filename = "uploaded_file" + os.path.splitext(filename)[1]

        return filename

    @classmethod
    def validate_filename(cls, filename: str) -> Tuple[bool, str, str]:
        """
        Validate a filename without reading file content.

        Args:
            filename: Filename to validate

        Returns:
            Tuple of (is_valid, error_message, safe_filename)
        """
        if not filename:
            return False, "No filename provided", ""

        safe_filename = cls._sanitize_filename(filename)

        ext = os.path.splitext(safe_filename)[1].lower()
        if ext not in cls.ALLOWED_EXTENSIONS:
            return (
                False,
                f"File extension '{ext}' not allowed",
                "",
            )

        return True, "", safe_filename

    @classmethod
    def validate_file_size(cls, size_bytes: int) -> Tuple[bool, str]:
        """
        Validate file size.

        Args:
            size_bytes: File size in bytes

        Returns:
            Tuple of (is_valid, error_message)
        """
        if size_bytes <= 0:
            return False, "File size must be greater than 0"

        if size_bytes > cls.MAX_FILE_SIZE:
            max_mb = cls.MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File size exceeds maximum of {max_mb:.0f}MB"

        return True, ""

    @classmethod
    def validate_file_content(cls, content: bytes) -> Tuple[bool, str]:
        """
        Validate file content (magic number check).

        Args:
            content: File content bytes

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not content:
            return False, "Empty file content"

        if len(content) > cls.MAX_FILE_SIZE:
            max_mb = cls.MAX_FILE_SIZE / (1024 * 1024)
            return False, f"File size exceeds maximum of {max_mb:.0f}MB"

        if not content.startswith(cls.PDF_MAGIC_NUMBER):
            return False, "File is not a valid PDF"

        return True, ""
