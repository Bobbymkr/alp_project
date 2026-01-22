from pathlib import Path

import pytest
from alp_project.scripts.prepare_payload import create_payload
from alp_project.scripts.verify_no_env import verify


def make_project(tmp_path: Path, with_chroma=False, env_nonempty=False):
    # Create minimal project structure
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("print('hi')")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "new_books").mkdir()
    for i in range(3):
        (tmp_path / "data" / "new_books" / f"book_{i}.txt").write_text("content")
    (tmp_path / "config.yaml").write_text("key: value")
    (tmp_path / "requirements.txt").write_text("pytest\n")
    if with_chroma:
        (tmp_path / "data" / "chroma_db").mkdir()
        (tmp_path / "data" / "chroma_db" / "meta.db").write_text("db")
    if env_nonempty:
        (tmp_path / ".env").write_text("SECRET=1")
    else:
        (tmp_path / ".env").write_text("")


def test_verify_env_empty(tmp_path):
    make_project(tmp_path, env_nonempty=False)
    assert verify(tmp_path) is True


def test_verify_env_fails(tmp_path):
    make_project(tmp_path, env_nonempty=True)
    assert verify(tmp_path) is False


def test_create_payload_success(tmp_path):
    make_project(tmp_path)
    out, chroma = create_payload(
        tmp_path, tmp_path / "payload.zip", fail_if_chroma=True
    )
    assert out.exists()
    assert chroma is False


def test_create_payload_with_chroma_fails(tmp_path):
    make_project(tmp_path, with_chroma=True)
    with pytest.raises(RuntimeError):
        create_payload(tmp_path, tmp_path / "payload.zip", fail_if_chroma=True)


def test_create_payload_with_chroma_allowed(tmp_path):
    make_project(tmp_path, with_chroma=True)
    out, chroma = create_payload(
        tmp_path, tmp_path / "payload.zip", fail_if_chroma=False
    )
    assert out.exists()
    assert chroma is True
