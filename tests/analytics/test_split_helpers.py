from pathlib import Path

import yaml

from src.analytics import AnalyticsEngine
from src.analytics_health import calculate_overall_status, format_file_size
from src.analytics_tuning import detect_vulnerabilities, get_tuning_config


def test_calculate_overall_status_prioritizes_empty_and_healthy_paths() -> None:
    assert calculate_overall_status({"document_count": 0, "deep_collection_count": 0}) == "Empty"
    assert calculate_overall_status(
        {
            "document_count": 10,
            "deep_collection_count": 0,
            "model_name": "phi3:mini",
            "cpu_usage_percent": 20,
        }
    ) == "Healthy"


def test_detect_vulnerabilities_flags_expected_conditions() -> None:
    result = detect_vulnerabilities(
        {
            "timings": {"retrieval_time": 6.2, "generation_time": 61.0},
            "quality": {"ends_with_punctuation": False},
            "config": {"chunk_size": 800, "max_tokens": 128},
            "metrics": {"answer_length": 10, "chunks_retrieved": 0},
        }
    )

    assert any("CHUNK_OVERFLOW" in item for item in result)
    assert any("TRUNCATION" in item for item in result)
    assert any("SLOW_GENERATION" in item for item in result)
    assert any("EMPTY_RESPONSE" in item for item in result)
    assert any("NO_CONTEXT" in item for item in result)


def test_get_tuning_config_extracts_expected_keys() -> None:
    config = {
        "text_processing": {"chunk_size": 256, "chunk_overlap": 32},
        "model": {
            "llm_max_tokens": 1024,
            "llm_temperature": 0.2,
            "embedding_device": "cpu",
        },
        "rag": {"retrieval_top_k": 7},
        "tuning": {"goal": "latency"},
    }

    result = get_tuning_config(config)

    assert result["chunk_size"] == 256
    assert result["chunk_overlap"] == 32
    assert result["max_tokens"] == 1024
    assert result["retrieval_top_k"] == 7
    assert result["tuning_targets"] == {"goal": "latency"}


def test_analytics_engine_uses_split_helpers(tmp_path: Path) -> None:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "model": {"llm_model_name": "phi3:mini", "embedding_device": "cpu"},
                "paths": {"chroma_db_dir": str(tmp_path / "missing_db")},
                "clara": {"enabled": False},
                "logs": {},
                "text_processing": {"chunk_size": 500, "chunk_overlap": 50},
                "rag": {"retrieval_top_k": 5},
                "tuning": {},
            }
        ),
        encoding="utf-8",
    )

    engine = AnalyticsEngine(str(config_path))

    assert engine.format_file_size(2048) == "2.00 KB"
    assert engine.get_status_badge("Healthy")
    assert engine.get_tuning_config()["chunk_size"] == 500
