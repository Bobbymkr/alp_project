import importlib
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.migration.migration_manager import (
    MigrationManager,
    MigrationResult,
    check_and_alert_migration,
)


def _build_config(tmpdir: str) -> dict:
    return {
        "model": {"embedding_model_name": "test-model"},
        "chromadb": {
            "persist_directory": str(Path(tmpdir) / "chroma"),
            "collection_name": "alp_knowledge_base",
        },
        "migration": {
            "state_file": str(Path(tmpdir) / "migration_state.json"),
            "lock_file": str(Path(tmpdir) / "migration.lock"),
            "failed_files_log": str(Path(tmpdir) / "migration_failed_files.log"),
        },
    }


def test_migration_result_reexport_preserves_payload() -> None:
    result = MigrationResult(
        success=True,
        message="done",
        documents_processed=3,
        time_elapsed_seconds=1.236,
        old_model="old",
        new_model="new",
        backup_location="backup-dir",
        failed_files=["a.txt"],
        validation_passed=True,
    )

    assert result.to_dict() == {
        "success": True,
        "message": "done",
        "documents_processed": 3,
        "time_elapsed_seconds": 1.24,
        "old_model": "old",
        "new_model": "new",
        "backup_location": "backup-dir",
        "failed_files": ["a.txt"],
        "validation_passed": True,
    }


def test_migration_manager_facade_delegates_split_helpers() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = MigrationManager(_build_config(tmpdir))

        with patch(
            "src.migration.migration_manager.validate_source_files",
            return_value=["doc-1.md"],
        ) as validate_mock:
            assert manager._validate_source_files() == ["doc-1.md"]
        validate_mock.assert_called_once_with(manager.config, manager.db_path)

        with patch(
            "src.migration.migration_manager.create_backup",
            return_value="backup-dir",
        ) as create_backup_mock:
            assert manager._create_backup() == "backup-dir"
        create_backup_mock.assert_called_once_with(manager.db_path)


def test_check_and_alert_migration_keeps_public_facade() -> None:
    fake_manager = SimpleNamespace(
        check_migration_needed=lambda: (True, "new-model", "old-model"),
        state_manager=SimpleNamespace(
            load_state=lambda: SimpleNamespace(read_only_mode=True)
        ),
    )

    with patch(
        "src.migration.migration_manager.MigrationManager",
        return_value=fake_manager,
    ):
        result = check_and_alert_migration({})

    assert result["migration_needed"] is True
    assert result["current_model"] == "new-model"
    assert result["stored_model"] == "old-model"
    assert result["read_only_mode"] is True
    assert result["alert"] is True

    package = importlib.import_module("src.migration")
    assert package.MigrationManager is MigrationManager
