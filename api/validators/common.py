"""
Common Validation Utilities
Shared validation functions for input sanitization and security checks.
"""

import re
from typing import List, Optional, Tuple


class ValidationError(Exception):
    """Custom validation error with field and message."""

    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


XSS_PATTERNS = [
    r"<\s*script",
    r"javascript\s*:",
    r"vbscript\s*:",
    r"data\s*:\s*text/html",
    r"on\w+\s*=",
    r"<\s*iframe",
    r"<\s*object",
    r"<\s*embed",
    r"<\s*form",
    r"expression\s*\(",
    r"<\s*img[^>]+onerror",
    r"<\s*svg[^>]+onload",
]

XSS_REGEX = re.compile("|".join(XSS_PATTERNS), re.IGNORECASE)

SQL_INJECTION_PATTERNS = [
    r"('\s*(OR|AND)\s*')",
    r"(--\s*$)",
    r"(;\s*DROP\s+)",
    r"(;\s*DELETE\s+)",
    r"(;\s*UPDATE\s+)",
    r"(;\s*INSERT\s+)",
    r"(UNION\s+SELECT)",
    r"('\s*=\s*')",
    r"('\s*OR\s*'[^']*'\s*=\s*')",
]

SQL_INJECTION_REGEX = re.compile("|".join(SQL_INJECTION_PATTERNS), re.IGNORECASE)

CONTROL_CHAR_REGEX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    """
    Sanitize a string by removing dangerous characters and trimming whitespace.

    Args:
        value: Input string to sanitize
        max_length: Optional maximum length

    Returns:
        Sanitized string

    Raises:
        ValidationError: If string exceeds max_length after sanitization
    """
    if not isinstance(value, str):
        raise ValidationError("Value must be a string")

    sanitized = value.strip()

    sanitized = CONTROL_CHAR_REGEX.sub("", sanitized)

    if max_length is not None and len(sanitized) > max_length:
        raise ValidationError(
            f"String exceeds maximum length of {max_length} characters"
        )

    return sanitized


def detect_xss(value: str) -> Tuple[bool, Optional[str]]:
    """
    Detect potential XSS patterns in a string.

    Args:
        value: String to check

    Returns:
        Tuple of (is_safe, detected_pattern)
    """
    if not isinstance(value, str):
        return True, None

    match = XSS_REGEX.search(value)
    if match:
        return False, match.group()

    return True, None


def detect_sql_injection(value: str) -> Tuple[bool, Optional[str]]:
    """
    Detect potential SQL injection patterns in a string.

    Args:
        value: String to check

    Returns:
        Tuple of (is_safe, detected_pattern)
    """
    if not isinstance(value, str):
        return True, None

    match = SQL_INJECTION_REGEX.search(value)
    if match:
        return False, match.group()

    return True, None


def validate_length(
    value: str, min_length: int = 0, max_length: int = 10000, field: str = "value"
) -> str:
    """
    Validate string length is within bounds.

    Args:
        value: String to validate
        min_length: Minimum allowed length
        max_length: Maximum allowed length
        field: Field name for error messages

    Returns:
        Validated string

    Raises:
        ValidationError: If length is out of bounds
    """
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string", field)

    length = len(value)

    if length < min_length:
        raise ValidationError(
            f"{field} must be at least {min_length} characters", field
        )

    if length > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters", field)

    return value


def validate_no_control_chars(value: str, field: str = "value") -> str:
    """
    Validate string contains no dangerous control characters.

    Args:
        value: String to validate
        field: Field name for error messages

    Returns:
        Validated string

    Raises:
        ValidationError: If control characters are found
    """
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string", field)

    allowed_control = {"\n", "\r", "\t"}

    for i, char in enumerate(value):
        if ord(char) < 32 and char not in allowed_control:
            raise ValidationError(
                f"{field} contains invalid control character at position {i}", field
            )

    return value


def validate_integer_range(
    value: int, min_val: int, max_val: int, field: str = "value"
) -> int:
    """
    Validate integer is within range.

    Args:
        value: Integer to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        field: Field name for error messages

    Returns:
        Validated integer

    Raises:
        ValidationError: If value is out of range
    """
    if not isinstance(value, int):
        raise ValidationError(f"{field} must be an integer", field)

    if value < min_val:
        raise ValidationError(f"{field} must be at least {min_val}", field)

    if value > max_val:
        raise ValidationError(f"{field} must be at most {max_val}", field)

    return value


def validate_float_range(
    value: float, min_val: float, max_val: float, field: str = "value"
) -> float:
    """
    Validate float is within range.

    Args:
        value: Float to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        field: Field name for error messages

    Returns:
        Validated float

    Raises:
        ValidationError: If value is out of range
    """
    if not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a number", field)

    if value < min_val:
        raise ValidationError(f"{field} must be at least {min_val}", field)

    if value > max_val:
        raise ValidationError(f"{field} must be at most {max_val}", field)

    return float(value)


def validate_list_length(
    value: List, min_length: int = 0, max_length: int = 100, field: str = "value"
) -> List:
    """
    Validate list length is within bounds.

    Args:
        value: List to validate
        min_length: Minimum allowed length
        max_length: Maximum allowed length
        field: Field name for error messages

    Returns:
        Validated list

    Raises:
        ValidationError: If length is out of bounds
    """
    if not isinstance(value, list):
        raise ValidationError(f"{field} must be a list", field)

    length = len(value)

    if length < min_length:
        raise ValidationError(f"{field} must have at least {min_length} items", field)

    if length > max_length:
        raise ValidationError(f"{field} must have at most {max_length} items", field)

    return value
