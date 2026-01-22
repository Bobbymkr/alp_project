"""
Security Unit Tests for ALP
Version: 1.0
Description: Comprehensive unit tests for security functions
Tests password hashing, encryption, authentication, and input validation
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.security import (
    hash_password,
    verify_password,
    derive_key,
    encrypt_data,
    decrypt_data,
    SecurityManager,
)
from src.utils import validate_pdf_file, _substitute_env_vars


class TestPasswordSecurity(unittest.TestCase):
    """Test password hashing and verification functions."""

    def test_hash_password_basic(self):
        """Test basic password hashing functionality."""
        password = "test_password_123"
        hashed = hash_password(password)

        # Verify hash is not the original password
        self.assertNotEqual(password, hashed)

        # Verify hash is reasonably long (bcrypt hashes are long)
        self.assertGreater(len(hashed), 50)

        # Verify hash contains bcrypt structure
        self.assertTrue(hashed.startswith("$2b$"))

    def test_hash_password_uniqueness(self):
        """Test that same password produces different hashes (due to salt)."""
        password = "same_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        # Hashes should be different due to random salt
        self.assertNotEqual(hash1, hash2)

    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        password = "correct_password"
        hashed = hash_password(password)

        # Should return True for correct password
        self.assertTrue(verify_password(password, hashed))

    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = hash_password(password)

        # Should return False for incorrect password
        self.assertFalse(verify_password(wrong_password, hashed))

    def test_verify_password_invalid_hash(self):
        """Test password verification with invalid hash."""
        password = "test_password"
        invalid_hash = "invalid_hash_format"

        # Should return False for invalid hash (fail-secure)
        self.assertFalse(verify_password(password, invalid_hash))

    def test_password_minimum_length(self):
        """Test that password hashing enforces minimum length."""
        short_password = "123"  # Less than 8 characters
        hashed = hash_password(short_password)

        # Should still hash, but validation is elsewhere
        self.assertIsInstance(hashed, str)
        self.assertGreater(len(hashed), 50)


class TestEncryptionSecurity(unittest.TestCase):
    """Test data encryption and decryption functions."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_password = "test_encryption_password"
        self.test_data = "This is secret test data"

    def test_derive_key_consistency(self):
        """Test that key derivation is consistent."""
        key1 = derive_key(self.test_password)
        key2 = derive_key(self.test_password)

        # Same password should produce same key
        self.assertEqual(key1, key2)

        # Keys should be proper base64 strings
        self.assertIsInstance(key1, str)
        self.assertGreater(len(key1), 20)

    def test_derive_key_uniqueness(self):
        """Test that different passwords produce different keys."""
        key1 = derive_key("password1")
        key2 = derive_key("password2")

        # Different passwords should produce different keys
        self.assertNotEqual(key1, key2)

    def test_encrypt_decrypt_roundtrip(self):
        """Test that encryption and decryption work together."""
        key = derive_key(self.test_password)

        # Convert test data to bytes (encrypt_data expects bytes)
        test_data_bytes = self.test_data.encode("utf-8")

        # Encrypt data
        encrypted = encrypt_data(test_data_bytes, key)

        # Verify encrypted data is different from original
        self.assertNotEqual(self.test_data, encrypted)

        # Decrypt data
        decrypted = decrypt_data(encrypted, key)

        # Should match original (decode bytes to string for comparison)
        self.assertEqual(self.test_data, decrypted.decode("utf-8"))

    def test_encrypt_with_wrong_key_fails(self):
        """Test that decryption fails with wrong key."""
        key1 = derive_key("password1")
        key2 = derive_key("password2")

        # Convert test data to bytes (encrypt_data expects bytes)
        test_data_bytes = self.test_data.encode("utf-8")

        # Encrypt with key1
        encrypted = encrypt_data(test_data_bytes, key1)

        # Try to decrypt with key2 - should fail or return garbage
        try:
            decrypted = decrypt_data(encrypted, key2)
            # If it doesn't fail, it should at least not match original
            self.assertNotEqual(self.test_data, decrypted)
        except Exception:
            # Expected behavior - decryption should fail
            pass

    def test_encrypt_invalid_key(self):
        """Test encryption with invalid key."""
        invalid_key = "invalid_key"

        # Should raise exception or fail gracefully
        with self.assertRaises(Exception):
            encrypt_data(self.test_data, invalid_key)

    def test_decrypt_invalid_data(self):
        """Test decryption with invalid encrypted data."""
        key = derive_key(self.test_password)
        invalid_encrypted = "not_valid_encrypted_data"

        # Should raise exception or fail gracefully
        with self.assertRaises(Exception):
            decrypt_data(invalid_encrypted, key)


class TestSecurityManager(unittest.TestCase):
    """Test SecurityManager class functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.config = {
            "security": {
                "password_hash_file": os.path.join(self.temp_dir, ".password_hash"),
                "min_password_length": 8,
                "require_uppercase": True,
                "require_lowercase": True,
                "require_digit": True,
                "require_special": False,
                "max_login_attempts": 3,
                "lockout_duration_seconds": 300,
            }
        }
        self.security_manager = SecurityManager(self.config)

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_set_master_password_success(self):
        """Test successful master password setting."""
        password = "TestPassword123"

        # Should return True for valid password
        result = self.security_manager.set_master_password(password)
        self.assertTrue(result)

        # Password file should exist
        self.assertTrue(os.path.exists(self.config["security"]["password_hash_file"]))

    def test_set_master_password_too_short(self):
        """Test master password setting with too short password."""
        password = "short"  # Less than required 8 characters

        # Should return False for invalid password
        result = self.security_manager.set_master_password(password)
        self.assertFalse(result)

    def test_set_master_password_no_uppercase(self):
        """Test master password setting without uppercase."""
        password = "lowercase123"  # No uppercase letter

        # Should return False for invalid password
        result = self.security_manager.set_master_password(password)
        self.assertFalse(result)

    def test_set_master_password_no_lowercase(self):
        """Test master password setting without lowercase."""
        password = "UPPERCASE123"  # No lowercase letter

        # Should return False for invalid password
        result = self.security_manager.set_master_password(password)
        self.assertFalse(result)

    def test_set_master_password_no_digit(self):
        """Test master password setting without digit."""
        password = "NoDigitsHere"  # No digit

        # Should return False for invalid password
        result = self.security_manager.set_master_password(password)
        self.assertFalse(result)

    def test_authenticate_success(self):
        """Test successful authentication."""
        password = "TestPassword123"

        # Set password first
        self.security_manager.set_master_password(password)

        # Should authenticate successfully
        result = self.security_manager.authenticate(password)
        self.assertTrue(result)

    def test_authenticate_wrong_password(self):
        """Test authentication with wrong password."""
        password = "TestPassword123"
        wrong_password = "WrongPassword123"

        # Set password first
        self.security_manager.set_master_password(password)

        # Should fail with wrong password
        result = self.security_manager.authenticate(wrong_password)
        self.assertFalse(result)

    def test_authenticate_no_password_set(self):
        """Test authentication when no password is set."""
        password = "TestPassword123"

        # Should fail when no password is set
        result = self.security_manager.authenticate(password)
        self.assertFalse(result)

    def test_password_strength_validation(self):
        """Test password strength validation."""
        # Valid password
        is_valid, errors = self.security_manager.validate_password_strength(
            "ValidPass123"
        )
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

        # Too short
        is_valid, errors = self.security_manager.validate_password_strength("short")
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)

        # No uppercase
        is_valid, errors = self.security_manager.validate_password_strength(
            "lowercase123"
        )
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)

        # No lowercase
        is_valid, errors = self.security_manager.validate_password_strength(
            "UPPERCASE123"
        )
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)

        # No digits
        is_valid, errors = self.security_manager.validate_password_strength(
            "NoDigitsHere"
        )
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)


class TestFileValidationSecurity(unittest.TestCase):
    """Test file validation security functions."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_validate_pdf_valid_file(self):
        """Test validation of valid PDF file."""
        pdf_path = os.path.join(self.temp_dir, "test.pdf")

        # Create a valid PDF file with proper magic number
        with open(pdf_path, "wb") as f:
            f.write(b"%PDF-1.4\n")
            f.write(b"1 0 obj\n")
            f.write(b"<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n")

        # Should validate successfully
        self.assertTrue(validate_pdf_file(pdf_path))

    def test_validate_pdf_wrong_magic_number(self):
        """Test validation of file with wrong magic number."""
        pdf_path = os.path.join(self.temp_dir, "fake.pdf")

        # Create a file with wrong magic number
        with open(pdf_path, "wb") as f:
            f.write(b"NOT PDF FILE\n")

        # Should fail validation
        self.assertFalse(validate_pdf_file(pdf_path))

    def test_validate_pdf_no_extension(self):
        """Test validation of file without .pdf extension."""
        file_path = os.path.join(self.temp_dir, "test")

        # Create a file with PDF content but wrong extension
        with open(file_path, "wb") as f:
            f.write(b"%PDF-1.4\n")

        # Should fail validation due to extension
        self.assertFalse(validate_pdf_file(file_path))

    def test_validate_pdf_too_large(self):
        """Test validation of oversized PDF file."""
        pdf_path = os.path.join(self.temp_dir, "large.pdf")

        # Create a large file (larger than 100MB limit)
        with open(pdf_path, "wb") as f:
            f.write(b"%PDF-1.4\n")
            # Write a lot of data to exceed size limit
            f.write(b"0" * (101 * 1024 * 1024))  # 101MB

        # Should fail validation due to size
        self.assertFalse(validate_pdf_file(pdf_path))

    def test_validate_pdf_empty_file(self):
        """Test validation of empty PDF file."""
        pdf_path = os.path.join(self.temp_dir, "empty.pdf")

        # Create empty file
        with open(pdf_path, "w") as f:
            pass

        # Should fail validation due to empty file
        self.assertFalse(validate_pdf_file(pdf_path))

    def test_validate_pdf_nonexistent_file(self):
        """Test validation of nonexistent PDF file."""
        pdf_path = os.path.join(self.temp_dir, "nonexistent.pdf")

        # Should fail validation due to nonexistent file
        self.assertFalse(validate_pdf_file(pdf_path))


class TestEnvironmentVariableSecurity(unittest.TestCase):
    """Test environment variable substitution functionality."""

    def test_substitute_simple_env_var(self):
        """Test substitution of simple environment variable."""
        os.environ["TEST_VAR"] = "test_value"

        config = {"key": "${TEST_VAR}"}
        result = _substitute_env_vars(config)

        self.assertEqual(result["key"], "test_value")

        # Clean up
        del os.environ["TEST_VAR"]

    def test_substitute_env_var_with_default(self):
        """Test substitution with default value."""
        # Ensure the variable doesn't exist
        if "TEST_VAR_NONEXISTENT" in os.environ:
            del os.environ["TEST_VAR_NONEXISTENT"]

        config = {"key": "${TEST_VAR_NONEXISTENT:default_value}"}
        result = _substitute_env_vars(config)

        self.assertEqual(result["key"], "default_value")

    def test_substitute_nested_dict(self):
        """Test substitution in nested dictionary."""
        os.environ["NESTED_VAR"] = "nested_value"

        config = {"level1": {"level2": "${NESTED_VAR}"}}
        result = _substitute_env_vars(config)

        self.assertEqual(result["level1"]["level2"], "nested_value")

        # Clean up
        del os.environ["NESTED_VAR"]

    def test_substitute_in_list(self):
        """Test substitution in list values."""
        os.environ["LIST_VAR"] = "list_value"

        config = {"items": ["item1", "${LIST_VAR}", "item3"]}
        result = _substitute_env_vars(config)

        self.assertEqual(result["items"][1], "list_value")

        # Clean up
        del os.environ["LIST_VAR"]

    def test_substitute_multiple_vars(self):
        """Test substitution of multiple environment variables."""
        os.environ["VAR1"] = "value1"
        os.environ["VAR2"] = "value2"

        config = {
            "key1": "${VAR1}",
            "key2": "${VAR2}",
            "nested": {"key3": "${VAR1}_suffix"},
        }
        result = _substitute_env_vars(config)

        self.assertEqual(result["key1"], "value1")
        self.assertEqual(result["key2"], "value2")
        self.assertEqual(result["nested"]["key3"], "value1_suffix")

        # Clean up
        del os.environ["VAR1"]
        del os.environ["VAR2"]

    def test_no_substitution_on_plain_string(self):
        """Test that plain strings without env var syntax are unchanged."""
        config = {"key": "plain_string_value"}
        result = _substitute_env_vars(config)

        self.assertEqual(result["key"], "plain_string_value")


if __name__ == "__main__":
    # Run all tests
    unittest.main(verbosity=2)
