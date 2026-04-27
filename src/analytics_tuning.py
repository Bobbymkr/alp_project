"""
Latency measurement and tuning helpers for the analytics subsystem.

This isolates benchmarking concerns from dashboard/system-health logic.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any


def run_latency_test(
    config: dict[str, Any] | None,
    logger: logging.Logger,
    test_query: str = "What is this document about?",
) -> dict[str, float | int | bool]:
    """Measure retrieval and generation latency with a lightweight breakdown."""
    latency_data: dict[str, float | int | bool] = {
        "retrieval_time": 0.0,
        "generation_time": 0.0,
        "total_time": 0.0,
        "answer_length": 0,
        "chunks_retrieved": 0,
        "is_complete": False,
    }

    if not config:
        return latency_data

    try:
        from src.chat import create_chat_engine

        chat_engine = create_chat_engine(config, logger)
        if not chat_engine:
            return latency_data

        total_start = time.time()

        retrieval_start = time.time()
        chunks = chat_engine.retrieve_context(test_query)
        retrieval_end = time.time()
        latency_data["retrieval_time"] = retrieval_end - retrieval_start
        latency_data["chunks_retrieved"] = len(chunks) if chunks else 0

        context = chat_engine.format_context(chunks) if chunks else ""
        prompt = chat_engine.build_prompt(test_query, context)

        generation_start = time.time()
        answer = chat_engine.generate_answer(prompt)
        generation_end = time.time()
        latency_data["generation_time"] = generation_end - generation_start

        total_end = time.time()
        latency_data["total_time"] = total_end - total_start
        latency_data["answer_length"] = len(answer) if answer else 0
        latency_data["is_complete"] = bool(
            answer and len(answer.strip()) > 0 and answer.strip()[-1] in ".!?\"'"
        )

        logger.info(
            f"Latency test completed: Retrieval={latency_data['retrieval_time']:.3f}s, "
            f"Generation={latency_data['generation_time']:.2f}s, "
            f"Total={latency_data['total_time']:.2f}s"
        )
    except Exception as exc:
        logger.error(f"Error during latency test: {exc}")

    return latency_data


def run_precise_latency_test(
    config: dict[str, Any] | None,
    logger: logging.Logger,
    test_query: str = "What is this document about?",
) -> dict[str, Any]:
    """Run the detailed latency benchmark used by tuning workflows."""
    result: dict[str, Any] = {
        "timestamp": datetime.now().isoformat(),
        "test_query": test_query,
        "timings": {
            "retrieval_time": 0.0,
            "context_format_time": 0.0,
            "prompt_build_time": 0.0,
            "generation_time": 0.0,
            "total_time": 0.0,
        },
        "metrics": {
            "chunks_retrieved": 0,
            "context_length": 0,
            "prompt_length": 0,
            "answer_length": 0,
        },
        "quality": {
            "is_complete": False,
            "ends_with_punctuation": False,
            "rating": "Unknown",
        },
        "config": {
            "chunk_size": 0,
            "max_tokens": 0,
            "device": "Unknown",
        },
        "vulnerabilities": [],
        "success": False,
    }

    if not config:
        result["error"] = "Configuration not loaded"
        return result

    try:
        from src.chat import create_chat_engine

        result["config"]["chunk_size"] = config.get("text_processing", {}).get(
            "chunk_size",
            500,
        )
        result["config"]["max_tokens"] = config.get("model", {}).get(
            "llm_max_tokens",
            512,
        )
        result["config"]["device"] = config.get("model", {}).get(
            "embedding_device",
            "cpu",
        )

        chat_engine = create_chat_engine(config, logger)
        if not chat_engine:
            result["error"] = "Failed to create chat engine"
            return result

        total_start = time.time()

        t1 = time.time()
        chunks = chat_engine.retrieve_context(test_query)
        t2 = time.time()
        result["timings"]["retrieval_time"] = t2 - t1
        result["metrics"]["chunks_retrieved"] = len(chunks) if chunks else 0

        t3 = time.time()
        context = chat_engine.format_context(chunks) if chunks else ""
        t4 = time.time()
        result["timings"]["context_format_time"] = t4 - t3
        result["metrics"]["context_length"] = len(context)

        t5 = time.time()
        prompt = chat_engine.build_prompt(test_query, context)
        t6 = time.time()
        result["timings"]["prompt_build_time"] = t6 - t5
        result["metrics"]["prompt_length"] = len(prompt)

        t7 = time.time()
        answer = chat_engine.generate_answer(prompt)
        t8 = time.time()
        result["timings"]["generation_time"] = t8 - t7
        result["metrics"]["answer_length"] = len(answer) if answer else 0

        total_end = time.time()
        result["timings"]["total_time"] = total_end - total_start

        if answer and len(answer.strip()) > 0:
            result["quality"]["ends_with_punctuation"] = answer.strip()[-1] in ".!?\"'"
            result["quality"]["is_complete"] = result["quality"][
                "ends_with_punctuation"
            ]

            answer_len = len(answer.strip())
            if answer_len < 50:
                result["quality"]["rating"] = "Bad"
            elif answer_len < 100:
                result["quality"]["rating"] = "OK"
            elif answer_len < 300:
                result["quality"]["rating"] = "Good"
            else:
                result["quality"]["rating"] = "Excellent"

            if not result["quality"]["is_complete"] and result["quality"]["rating"] in {
                "Good",
                "Excellent",
            }:
                result["quality"]["rating"] = "OK"

        result["vulnerabilities"] = detect_vulnerabilities(result)
        result["success"] = True
    except Exception as exc:
        result["error"] = str(exc)
        logger.error(f"Error in precise latency test: {exc}")

    return result


def detect_vulnerabilities(test_result: dict[str, Any]) -> list[str]:
    """Interpret benchmark results into user-facing tuning warnings."""
    vulnerabilities: list[str] = []

    timings = test_result.get("timings", {})
    quality = test_result.get("quality", {})
    config = test_result.get("config", {})

    retrieval_time = timings.get("retrieval_time", 0)
    if retrieval_time > 5.0:
        vulnerabilities.append(
            f"CHUNK_OVERFLOW: Retrieval took {retrieval_time:.1f}s (>5s). "
            f"Consider reducing chunk_size from {config.get('chunk_size', 'unknown')}"
        )

    if not quality.get("ends_with_punctuation", True):
        vulnerabilities.append(
            f"TRUNCATION: Answer may be cut off (no ending punctuation). "
            f"Consider increasing max_tokens from {config.get('max_tokens', 'unknown')}"
        )

    generation_time = timings.get("generation_time", 0)
    if generation_time > 60.0:
        vulnerabilities.append(
            f"SLOW_GENERATION: Generation took {generation_time:.1f}s (>60s on CPU). "
            "Consider reducing max_tokens or using GPU"
        )

    answer_length = test_result.get("metrics", {}).get("answer_length", 0)
    if answer_length < 20:
        vulnerabilities.append(
            f"EMPTY_RESPONSE: Answer too short ({answer_length} chars). "
            "Check if documents are ingested and relevant"
        )

    chunks = test_result.get("metrics", {}).get("chunks_retrieved", 0)
    if chunks == 0:
        vulnerabilities.append(
            "NO_CONTEXT: No relevant chunks found. "
            "Ensure documents are ingested and query is relevant"
        )

    return vulnerabilities


def get_tuning_config(config: dict[str, Any] | None) -> dict[str, Any]:
    """Return the subset of configuration used by tuning workflows."""
    if not config:
        return {}

    return {
        "chunk_size": config.get("text_processing", {}).get("chunk_size", 500),
        "chunk_overlap": config.get("text_processing", {}).get("chunk_overlap", 50),
        "max_tokens": config.get("model", {}).get("llm_max_tokens", 512),
        "temperature": config.get("model", {}).get("llm_temperature", 0.1),
        "device": config.get("model", {}).get("embedding_device", "cpu"),
        "retrieval_top_k": config.get("rag", {}).get("retrieval_top_k", 5),
        "tuning_targets": config.get("tuning", {}),
    }


def log_tuning_result(
    config: dict[str, Any] | None,
    logger: logging.Logger,
    test_type: str,
    param_name: str,
    param_value: Any,
    latency: dict[str, float],
    quality: str,
    notes: str = "",
) -> bool:
    """Append a tuning run summary to the configured results log."""
    if not config:
        return False

    try:
        results_file = config.get("tuning", {}).get(
            "results_file",
            "logs/tuning_results.txt",
        )
        timestamp = datetime.now().isoformat()

        with open(results_file, "a", encoding="utf-8") as handle:
            handle.write(f"\n[{timestamp}] {test_type}: {param_name}={param_value}\n")
            handle.write(f"  Retrieval: {latency.get('retrieval_time', 0):.3f}s | ")
            handle.write(f"Generation: {latency.get('generation_time', 0):.1f}s | ")
            handle.write(f"Total: {latency.get('total_time', 0):.1f}s | ")
            handle.write(f"Quality: {quality}\n")
            if notes:
                handle.write(f"  Notes: {notes}\n")

        logger.info(f"Tuning result logged: {test_type} {param_name}={param_value}")
        return True
    except Exception as exc:
        logger.error(f"Failed to log tuning result: {exc}")
        return False
