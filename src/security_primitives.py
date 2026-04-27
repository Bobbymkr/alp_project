"""
Foundational cryptographic primitives for ALP security workflows.

These functions are intentionally stateless so they can be reused by the
higher-level security manager and tested in isolation.
"""

from __future__ import annotations

import base64
import hashlib

import bcrypt
from cryptography.fernet import Fernet


def hash_password(plain_password: str) -> str:
    """Hash a password using bcrypt and return the encoded hash string."""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password_bytes, salt)
    return hashed_bytes.decode("utf-8")


def verify_password(plain_password: str, hashed: str) -> bool:
    """Verify a plain password against a bcrypt hash string."""
    try:
        password_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False


def derive_key(password: str, legacy: bool = False) -> str:
    """Derive a hex encryption key from a password."""
    if legacy:
        key_hash = hashlib.sha256(password.encode("utf-8"))
        return key_hash.hexdigest()

    system_salt = b"alp_system_static_salt_v2"
    key = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=password.encode("utf-8"),
        salt=system_salt,
        iterations=600_000,
        dklen=32,
    )
    return key.hex()


def normalize_fernet_key(password_key: str) -> bytes:
    """Convert a hex key into a Fernet-compatible base64 key."""
    key_bytes = bytes.fromhex(password_key)

    if len(key_bytes) > 32:
        key_bytes = key_bytes[:32]
    elif len(key_bytes) < 32:
        key_bytes = key_bytes + b"\x00" * (32 - len(key_bytes))

    return base64.urlsafe_b64encode(key_bytes)


def encrypt_data(data_bytes: bytes, password_key: str) -> bytes:
    """Encrypt raw bytes using a password-derived Fernet key."""
    fernet = Fernet(normalize_fernet_key(password_key))
    return fernet.encrypt(data_bytes)


def decrypt_data(encrypted_bytes: bytes, password_key: str) -> bytes:
    """Decrypt raw bytes using a password-derived Fernet key."""
    fernet = Fernet(normalize_fernet_key(password_key))
    return fernet.decrypt(encrypted_bytes)


def generate_encryption_key() -> bytes:
    """Generate a fresh Fernet encryption key."""
    return Fernet.generate_key()


def encrypt_bytes_with_key(data: bytes, key: bytes) -> bytes:
    """Encrypt raw bytes using an already-generated Fernet key."""
    return Fernet(key).encrypt(data)


def decrypt_bytes_with_key(data: bytes, key: bytes) -> bytes:
    """Decrypt raw bytes using an already-generated Fernet key."""
    return Fernet(key).decrypt(data)
