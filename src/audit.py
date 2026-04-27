"""
Audit module facade for ALP.

The public audit entrypoints stay here for compatibility while the underlying
responsibilities live in smaller focused modules.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    chromadb = None
    Settings = None
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available. Audit module will not work.")

from src.audit_llm import LLMManager, TRANSFORMERS_AVAILABLE
from src.audit_logging import log_audit_report, write_log
from src.audit_reasoning import answer_quiz, generate_quiz, verify_truth

__all__ = [
    "CHROMADB_AVAILABLE",
    "TRANSFORMERS_AVAILABLE",
    "LLMManager",
    "generate_quiz",
    "verify_truth",
    "answer_quiz",
    "verify_document",
    "log_audit_report",
    "write_log",
]


def _error_result(error_msg: str) -> Dict[str, Any]:
    """Build the standard error result shape for audit failures."""
    return {
        "score": 0,
        "total_questions": 3,
        "status": "ERROR",
        "questions": [],
        "source_file": None,
        "error": error_msg,
    }


def verify_document(
    file_hash: str,
    config: Dict[str, Any],
    logger: logging.Logger,
    focus_role: str = "beginner",
) -> Dict[str, Any]:
    """
    Verify a document by generating quiz questions and evaluating answers.
    """
    if not CHROMADB_AVAILABLE:
        error_msg = "ChromaDB not available. Cannot verify document."
        logger.error(error_msg)
        return _error_result(error_msg)

    if not TRANSFORMERS_AVAILABLE:
        error_msg = "transformers not available. Cannot verify document."
        logger.error(error_msg)
        return _error_result(error_msg)

    try:
        chroma_config = config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_directory = chroma_config.get("persist_directory", "data/chroma_db")

        client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
        collection = client.get_or_create_collection(name=collection_name)

        logger.info(f"Retrieving document chunks for file_hash: {file_hash[:16]}...")
        results = collection.get(
            where={"file_hash": file_hash},
            limit=None,
        )

        if not results or not results.get("ids") or len(results["ids"]) == 0:
            error_msg = f"No chunks found for file_hash: {file_hash[:16]}..."
            logger.warning(error_msg)
            return _error_result(error_msg)

        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])

        source_file = None
        if metadatas:
            source_file = metadatas[0].get("source_file", None)

        context = "\n\n".join(documents)
        logger.info(f"Retrieved {len(documents)} chunks for verification")

        llm_manager = LLMManager(config, logger)

        logger.info(f"Generating quiz questions (focus_role={focus_role})...")
        print("Generating questions... Please wait.", flush=True)
        questions = generate_quiz(context, llm_manager, focus_role=focus_role)

        logger.info("Answering quiz questions...")
        answers = answer_quiz(questions, context, llm_manager)

        traditional_score = sum(1 for ans in answers if ans.get("is_valid", False))
        truth_score = sum(ans.get("truth_score", 0) for ans in answers)
        total_questions = len(questions)

        final_score = truth_score if truth_score > 0 else traditional_score

        if final_score >= 6:
            status = "PASS"
        elif final_score >= 3:
            status = "REVIEW NEEDED"
        else:
            status = "URGENT REVIEW"

        high_confidence = sum(1 for ans in answers if ans.get("truth_score", 0) >= 2)
        fake_citations = sum(
            1
            for ans in answers
            if ans.get("is_valid", False) and ans.get("truth_score", 0) == 0
        )

        if fake_citations > 0:
            logger.warning(
                f"[AUDITOR] Detected {fake_citations} fake citations out of {total_questions} questions"
            )

        logger.info(
            f"[AUDITOR] Truth Verification: {final_score}/9 possible, "
            f"{high_confidence} high-confidence answers"
        )

        result = {
            "score": final_score,
            "traditional_score": traditional_score,
            "truth_score": truth_score,
            "total_questions": total_questions,
            "status": status,
            "questions": answers,
            "source_file": source_file,
            "error": None,
            "high_confidence_count": high_confidence,
            "fake_citation_count": fake_citations,
        }

        log_audit_report(result, file_hash, config, logger)

        logger.info(f"Audit complete: {result['score']}/{total_questions} - {status}")
        return result

    except Exception as e:
        error_msg = f"Error verifying document: {str(e)}"
        logger.error(error_msg)
        return _error_result(error_msg)
