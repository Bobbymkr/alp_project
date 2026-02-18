"""
Input Validation Unit Tests
Tests for API input validation and security features.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.validators.common import (
    detect_xss,
    detect_sql_injection,
    sanitize_string,
    validate_length,
    validate_no_control_chars,
    ValidationError,
)
from api.validators.chat import ChatValidator
from api.validators.upload import UploadValidator
from api.validators.source import SourceValidator
from api.models.chat import ChatRequest, BatchChatRequest
from pydantic import ValidationError as PydanticValidationError


class TestXSSDetection(unittest.TestCase):
    """Test XSS pattern detection."""

    def test_safe_string(self):
        """Test that safe strings pass."""
        safe_strings = [
            "What is machine learning?",
            "Hello world",
            "How do I configure the API?",
            "Query with numbers 123 and symbols !@#",
        ]
        for s in safe_strings:
            is_safe, pattern = detect_xss(s)
            self.assertTrue(is_safe, f"String should be safe: {s}")

    def test_script_tag(self):
        """Test detection of script tags."""
        is_safe, pattern = detect_xss("<script>alert('xss')</script>")
        self.assertFalse(is_safe)
        self.assertIsNotNone(pattern)

    def test_javascript_protocol(self):
        """Test detection of javascript: protocol."""
        is_safe, pattern = detect_xss("javascript:alert('xss')")
        self.assertFalse(is_safe)

    def test_event_handlers(self):
        """Test detection of event handlers."""
        dangerous = [
            '<img onerror="alert(1)">',
            '<svg onload="alert(1)">',
            '<body onload="alert(1)">',
        ]
        for s in dangerous:
            is_safe, _ = detect_xss(s)
            self.assertFalse(is_safe, f"Should detect: {s}")

    def test_iframe_detection(self):
        """Test detection of iframe tags."""
        is_safe, _ = detect_xss("<iframe src='evil.com'>")
        self.assertFalse(is_safe)


class TestStringLengthValidation(unittest.TestCase):
    """Test string length validation."""

    def test_valid_length(self):
        """Test strings within valid range."""
        result = validate_length("Hello", min_length=1, max_length=100)
        self.assertEqual(result, "Hello")

    def test_too_short(self):
        """Test string below minimum length."""
        with self.assertRaises(ValidationError):
            validate_length("Hi", min_length=5, max_length=100)

    def test_too_long(self):
        """Test string above maximum length."""
        long_string = "A" * 200
        with self.assertRaises(ValidationError):
            validate_length(long_string, min_length=1, max_length=100)


class TestControlCharacterValidation(unittest.TestCase):
    """Test control character validation."""

    def test_allowed_control_chars(self):
        """Test that newline, tab, carriage return are allowed."""
        strings = ["Hello\nWorld", "Tab\there", "Line\r\nEnd"]
        for s in strings:
            result = validate_no_control_chars(s)
            self.assertEqual(result, s)

    def test_null_byte_rejected(self):
        """Test that null bytes are rejected."""
        with self.assertRaises(ValidationError):
            validate_no_control_chars("Hello\x00World")

    def test_control_chars_rejected(self):
        """Test that other control characters are rejected."""
        with self.assertRaises(ValidationError):
            validate_no_control_chars("Hello\x01World")


class TestChatValidator(unittest.TestCase):
    """Test chat query validation."""

    def test_valid_query(self):
        """Test valid query passes."""
        result = ChatValidator.validate_query("What is machine learning?")
        self.assertEqual(result, "What is machine learning?")

    def test_query_trimmed(self):
        """Test that query is trimmed."""
        result = ChatValidator.validate_query("  Hello World  ")
        self.assertEqual(result, "Hello World")

    def test_too_short_query(self):
        """Test query below minimum length."""
        with self.assertRaises(ValidationError):
            ChatValidator.validate_query("Hi")

    def test_too_long_query(self):
        """Test query above maximum length."""
        long_query = "A" * 15000
        with self.assertRaises(ValidationError):
            ChatValidator.validate_query(long_query)

    def test_xss_in_query(self):
        """Test XSS in query is rejected."""
        with self.assertRaises(ValidationError):
            ChatValidator.validate_query("<script>alert('xss')</script>")

    def test_batch_valid(self):
        """Test valid batch queries."""
        queries = ["Query 1?", "Query 2?", "Query 3?"]
        result = ChatValidator.validate_batch_queries(queries)
        self.assertEqual(len(result), 3)

    def test_batch_too_large(self):
        """Test batch size limit."""
        queries = [f"Query {i}?" for i in range(15)]
        with self.assertRaises(ValidationError):
            ChatValidator.validate_batch_queries(queries)

    def test_temperature_range(self):
        """Test temperature validation."""
        self.assertEqual(ChatValidator.validate_temperature(0.5), 0.5)
        self.assertEqual(ChatValidator.validate_temperature(2.0), 2.0)

        with self.assertRaises(ValidationError):
            ChatValidator.validate_temperature(3.0)

        with self.assertRaises(ValidationError):
            ChatValidator.validate_temperature(-0.1)

    def test_max_chunks_range(self):
        """Test max_chunks validation."""
        self.assertEqual(ChatValidator.validate_max_chunks(5), 5)

        with self.assertRaises(ValidationError):
            ChatValidator.validate_max_chunks(0)

        with self.assertRaises(ValidationError):
            ChatValidator.validate_max_chunks(15)


class TestPydanticModels(unittest.TestCase):
    """Test Pydantic model validation."""

    def test_chat_request_valid(self):
        """Test valid ChatRequest."""
        request = ChatRequest(query="What is AI?")
        self.assertEqual(request.query, "What is AI?")

    def test_chat_request_trimmed(self):
        """Test ChatRequest trims query."""
        request = ChatRequest(query="  Hello World  ")
        self.assertEqual(request.query, "Hello World")

    def test_chat_request_too_short(self):
        """Test ChatRequest rejects short query."""
        with self.assertRaises(PydanticValidationError):
            ChatRequest(query="Hi")

    def test_chat_request_too_long(self):
        """Test ChatRequest rejects long query."""
        with self.assertRaises(PydanticValidationError):
            ChatRequest(query="A" * 15000)

    def test_chat_request_xss(self):
        """Test ChatRequest rejects XSS."""
        with self.assertRaises(PydanticValidationError):
            ChatRequest(query="<script>alert(1)</script>")

    def test_batch_request_valid(self):
        """Test valid BatchChatRequest."""
        request = BatchChatRequest(
            queries=["Query 1?", "Query 2?"],
            max_chunks=5,
            temperature=0.7,
        )
        self.assertEqual(len(request.queries), 2)

    def test_batch_request_limit(self):
        """Test BatchChatRequest limit."""
        with self.assertRaises(PydanticValidationError):
            BatchChatRequest(queries=[f"Q{i}?" for i in range(15)])

    def test_batch_request_temperature_invalid(self):
        """Test BatchChatRequest temperature validation."""
        with self.assertRaises(PydanticValidationError):
            BatchChatRequest(queries=["Q?"], temperature=3.0)


class TestSourceValidator(unittest.TestCase):
    """Test source validation with SSRF protection."""

    def test_youtube_url(self):
        """Test YouTube URL validation."""
        urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "http://youtube.com/watch?v=test",
        ]
        for url in urls:
            is_valid, error, source_type = SourceValidator.validate(url)
            self.assertTrue(is_valid, f"Should be valid: {url}")
            self.assertEqual(source_type, "youtube")

    def test_regular_url(self):
        """Test regular URL validation."""
        is_valid, error, source_type = SourceValidator.validate(
            "https://example.com/page"
        )
        self.assertTrue(is_valid)
        self.assertEqual(source_type, "url")

    def test_local_file_valid(self):
        """Test local file path validation."""
        valid_paths = [
            "document.pdf",
            "/path/to/audio.mp3",
            "video.mp4",
        ]
        for path in valid_paths:
            is_valid, error, source_type = SourceValidator.validate(path)
            self.assertTrue(is_valid, f"Should be valid: {path}")

    def test_localhost_blocked(self):
        """Test that localhost is blocked."""
        urls = [
            "http://localhost/admin",
            "http://127.0.0.1/admin",
            "http://0.0.0.0/admin",
        ]
        for url in urls:
            is_valid, error, _ = SourceValidator.validate(url)
            self.assertFalse(is_valid, f"Should be blocked: {url}")
            self.assertIn("not allowed", error.lower())

    def test_private_ip_blocked(self):
        """Test that private IPs are blocked."""
        urls = [
            "http://192.168.1.1/admin",
            "http://10.0.0.1/admin",
            "http://172.16.0.1/admin",
        ]
        for url in urls:
            is_valid, error, _ = SourceValidator.validate(url)
            self.assertFalse(is_valid, f"Should be blocked: {url}")

    def test_path_traversal_blocked(self):
        """Test that path traversal is blocked."""
        paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32",
            "/etc/../etc/passwd",
        ]
        for path in paths:
            is_valid, error, _ = SourceValidator.validate(path)
            self.assertFalse(is_valid, f"Should be blocked: {path}")

    def test_unsupported_scheme(self):
        """Test that unsupported schemes are blocked."""
        urls = [
            "ftp://example.com/file",
            "file:///etc/passwd",
        ]
        for url in urls:
            is_valid, error, _ = SourceValidator.validate(url)
            self.assertFalse(is_valid, f"Should be blocked: {url}")


class TestUploadValidator(unittest.TestCase):
    """Test upload validation."""

    def test_filename_sanitization(self):
        """Test filename sanitization."""
        safe = UploadValidator._sanitize_filename("../../../evil.pdf")
        self.assertNotIn("..", safe)

    def test_allowed_extensions(self):
        """Test allowed extensions."""
        is_valid, _, _ = UploadValidator.validate_filename("document.pdf")
        self.assertTrue(is_valid)

    def test_blocked_extensions(self):
        """Test blocked extensions."""
        is_valid, error, _ = UploadValidator.validate_filename("evil.exe")
        self.assertFalse(is_valid)

    def test_file_size_validation(self):
        """Test file size validation."""
        is_valid, _ = UploadValidator.validate_file_size(1024)
        self.assertTrue(is_valid)

        is_valid, _ = UploadValidator.validate_file_size(200 * 1024 * 1024)
        self.assertFalse(is_valid)

    def test_pdf_magic_number(self):
        """Test PDF magic number validation."""
        valid_pdf = b"%PDF-1.4 content here"
        is_valid, _ = UploadValidator.validate_file_content(valid_pdf)
        self.assertTrue(is_valid)

        invalid_pdf = b"Not a PDF file"
        is_valid, error = UploadValidator.validate_file_content(invalid_pdf)
        self.assertFalse(is_valid)
        self.assertIn("PDF", error)


if __name__ == "__main__":
    unittest.main(verbosity=2)
