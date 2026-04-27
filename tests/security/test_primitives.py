from pathlib import Path

from src.security import SecurityManager
from src.security_primitives import (
    decrypt_bytes_with_key,
    decrypt_data,
    derive_key,
    encrypt_bytes_with_key,
    encrypt_data,
    generate_encryption_key,
    hash_password,
    verify_password,
)


def test_password_hash_round_trip() -> None:
    hashed = hash_password("StrongPass123")
    assert hashed != "StrongPass123"
    assert verify_password("StrongPass123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_password_derived_encryption_round_trip() -> None:
    key = derive_key("StrongPass123")
    payload = b"secret payload"
    encrypted = encrypt_data(payload, key)
    decrypted = decrypt_data(encrypted, key)

    assert encrypted != payload
    assert decrypted == payload


def test_generated_fernet_key_round_trip() -> None:
    key = generate_encryption_key()
    payload = b"backup bytes"

    encrypted = encrypt_bytes_with_key(payload, key)
    decrypted = decrypt_bytes_with_key(encrypted, key)

    assert decrypted == payload


def test_security_manager_delegates_to_split_primitives(tmp_path: Path) -> None:
    password_file = tmp_path / ".password_hash"
    audit_log = tmp_path / "security_audit.log"

    manager = SecurityManager(
        {
            "security": {
                "password_hash_file": str(password_file),
                "audit_log_file": str(audit_log),
            },
            "paths": {"backups_dir": str(tmp_path / "backups")},
        }
    )

    hashed = manager.hash_password("StrongPass123")
    assert manager.verify_password("StrongPass123", hashed) is True

    key = manager.generate_encryption_key()
    source_path = tmp_path / "plain.txt"
    encrypted_path = tmp_path / "plain.enc"
    restored_path = tmp_path / "plain.restored.txt"
    source_path.write_bytes(b"file contents")

    assert manager.encrypt_file(str(source_path), str(encrypted_path), key) is True
    assert manager.decrypt_file(str(encrypted_path), str(restored_path), key) is True
    assert restored_path.read_bytes() == b"file contents"
