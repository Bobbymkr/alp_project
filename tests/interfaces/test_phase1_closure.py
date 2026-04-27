import logging
from types import SimpleNamespace
from unittest.mock import patch

from src.interfaces.fallback import FallbackReason
from src.interfaces.fallback import ABCFallbackManager
from src.interfaces.factories import (
    create_fallback_manager,
    create_vector_store_from_config,
)
from src.interfaces.vector_store import ABCVectorStore


class StubLegacyFallbackManager:
    def __init__(self) -> None:
        self.hardware_profile = {
            "has_gpu": False,
            "gpu_name": None,
            "gpu_memory_gb": 0.0,
            "system_memory_gb": 16.0,
        }
        self.performance_history = []

    def get_optimal_device(self, prefer_gpu: bool = True) -> str:
        _ = prefer_gpu
        return "cpu"

    def should_fallback_to_standard(self) -> bool:
        return False

    def get_performance_recommendations(self) -> list[str]:
        return ["Use CPU mode"]

    def optimize_settings(self) -> dict[str, int]:
        return {"batch_size": 2}

    def _check_memory_availability(self) -> bool:
        return True


class StubLegacyChromaManager:
    def __init__(self) -> None:
        self.collection_name = "test"
        self.client = object()
        self.collection = None
        self.initialized = False

    def initialize_collection(self) -> None:
        self.initialized = True
        self.collection = SimpleNamespace(name="test")

    def get_collection_stats(self) -> dict[str, int]:
        return {"document_count": 7}

    def check_duplicate(self, file_hash: str) -> bool:
        return file_hash == "dup"


def test_create_fallback_manager_wraps_legacy_manager() -> None:
    with patch(
        "src.clara_fallback.create_fallback_manager",
        return_value=StubLegacyFallbackManager(),
    ):
        manager = create_fallback_manager({}, logging.getLogger(__name__))

    assert isinstance(manager, ABCFallbackManager)
    assert manager.get_hardware_report().has_gpu is False
    decision = manager.should_fallback(FallbackReason.GPU_UNAVAILABLE)
    assert decision.should_fallback is True


def test_create_vector_store_from_config_returns_interface_adapter() -> None:
    stub_manager = StubLegacyChromaManager()
    with patch(
        "src.ingestion.chromadb_manager.create_chromadb_manager",
        return_value=stub_manager,
    ):
        vector_store = create_vector_store_from_config(
            {},
            logging.getLogger(__name__),
        )

    assert isinstance(vector_store, ABCVectorStore)
    assert vector_store.check_duplicate("dup") is True
    stats = vector_store.get_collection_stats()
    assert stats["document_count"] == 7
