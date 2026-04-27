import logging
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import src.audit as audit
import src.audit_llm as audit_llm
import src.audit_logging as audit_logging
import src.audit_reasoning as audit_reasoning


def test_audit_facade_reexports_split_helpers() -> None:
    assert audit.LLMManager is audit_llm.LLMManager
    assert audit.generate_quiz is audit_reasoning.generate_quiz
    assert audit.verify_truth is audit_reasoning.verify_truth
    assert audit.answer_quiz is audit_reasoning.answer_quiz
    assert audit.log_audit_report is audit_logging.log_audit_report
    assert audit.write_log is audit_logging.write_log


def test_verify_document_uses_split_helpers() -> None:
    fake_collection = MagicMock()
    fake_collection.get.return_value = {
        "ids": ["chunk-1", "chunk-2"],
        "documents": ["alpha", "beta"],
        "metadatas": [{"source_file": "docs/sample.pdf"}],
    }

    fake_client = MagicMock()
    fake_client.get_or_create_collection.return_value = fake_collection

    fake_settings = SimpleNamespace
    fake_llm_manager = object()
    fake_answers = [
        {"is_valid": True, "truth_score": 3},
        {"is_valid": True, "truth_score": 2},
        {"is_valid": False, "truth_score": 1},
    ]

    with patch.object(audit, "CHROMADB_AVAILABLE", True), patch.object(
        audit, "TRANSFORMERS_AVAILABLE", True
    ), patch.object(
        audit, "chromadb", SimpleNamespace(PersistentClient=MagicMock(return_value=fake_client))
    ), patch.object(
        audit, "Settings", fake_settings
    ), patch.object(
        audit, "LLMManager", return_value=fake_llm_manager
    ) as mock_llm, patch.object(
        audit, "generate_quiz", return_value=["Q1", "Q2", "Q3"]
    ) as mock_generate, patch.object(
        audit, "answer_quiz", return_value=fake_answers
    ) as mock_answer, patch.object(
        audit, "log_audit_report"
    ) as mock_log:
        result = audit.verify_document(
            "abc123hash",
            {"chromadb": {"collection_name": "kb", "persist_directory": "tmp/chroma"}},
            logging.getLogger(__name__),
            focus_role="expert",
        )

    assert result["score"] == 6
    assert result["truth_score"] == 6
    assert result["traditional_score"] == 2
    assert result["status"] == "PASS"
    assert result["source_file"] == "docs/sample.pdf"

    mock_llm.assert_called_once()
    mock_generate.assert_called_once_with("alpha\n\nbeta", fake_llm_manager, focus_role="expert")
    mock_answer.assert_called_once_with(["Q1", "Q2", "Q3"], "alpha\n\nbeta", fake_llm_manager)
    mock_log.assert_called_once()
