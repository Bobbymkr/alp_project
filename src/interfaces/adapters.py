"""
Adapters that bridge legacy ALP components to the Phase 1 interfaces.

These wrappers let us migrate consumers to stable contracts without forcing
an all-at-once rewrite of the underlying implementations.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

from src.interfaces.fallback import (
    ABCFallbackManager,
    FallbackConfig,
    FallbackReason,
    FallbackResult,
    FallbackTarget,
    HardwareReport,
)
from src.interfaces.knowledge_graph import (
    ABCKnowledgeGraphProvider,
    EdgeData,
    KnowledgeGraphStats,
    NodeData,
)
from src.interfaces.llm_client import (
    ABCLLMClient,
    LLMConfig,
    LLMConnectionError,
    LLMError,
    LLMModelNotFoundError,
    LLMOutOfMemoryError,
    LLMResponse,
    LLMTimeoutError,
)
from src.interfaces.vector_store import (
    ABCVectorStore,
    SearchResult,
    VectorStoreError,
)
from src.learning.graph_contracts import Edge, KnowledgeGraphProvider, Node


class LegacyKnowledgeGraphAdapter(ABCKnowledgeGraphProvider):
    """Expose a legacy knowledge graph provider through the new interface."""

    def __init__(self, provider: KnowledgeGraphProvider):
        self._provider = provider

    def __getattr__(self, name: str) -> Any:
        return getattr(self._provider, name)

    def connect(self) -> bool:
        return self._provider.connect()

    def disconnect(self) -> None:
        self._provider.disconnect()

    def is_connected(self) -> bool:
        return self._provider.is_connected()

    def add_node(self, node_id: str, data: NodeData) -> None:
        node = Node(
            id=node_id,
            label=data.label,
            type=data.node_type,
            properties=self._metadata_to_properties(data),
        )
        if not self._provider.add_node(node):
            raise ValueError(f"Failed to add node '{node_id}'")

    def add_edge(self, edge_id: str, data: EdgeData) -> None:
        edge = Edge(
            source_id=data.source,
            target_id=data.target,
            relationship=data.relation,
            properties=self._edge_properties(data),
        )
        if not self._provider.add_edge(edge):
            raise ValueError(f"Failed to add edge '{edge_id}'")

    def get_node(self, node_id: str) -> NodeData | None:
        legacy_node = self._provider.get_node(node_id)
        if legacy_node is None:
            return None
        return NodeData(
            label=legacy_node.label,
            node_type=legacy_node.type,
            source_file=self._string_or_none(legacy_node.properties.get("source_file")),
            source_location=self._string_or_none(
                legacy_node.properties.get("source_location")
            ),
            metadata={
                str(k): str(v)
                for k, v in legacy_node.properties.items()
                if k not in {"source_file", "source_location"}
            }
            or None,
        )

    def get_neighbors(self, node_id: str) -> Iterator[tuple[str, EdgeData]]:
        neighborhood = self._provider.get_neighbors(node_id, depth=1)
        nodes = {
            str(node.get("id")): node
            for node in neighborhood.get("nodes", [])
            if str(node.get("id")) != node_id
        }

        for link in neighborhood.get("links", []):
            source = str(link.get("source", ""))
            target = str(link.get("target", ""))
            if source == node_id and target in nodes:
                yield target, self._edge_from_link(source, target, link)
            elif target == node_id and source in nodes:
                yield source, self._edge_from_link(source, target, link)

    def search_nodes(self, query: str, limit: int = 10) -> Iterator[NodeData]:
        query_lower = query.lower()
        count = 0
        for node in self._provider.export_graph().get("nodes", []):
            if count >= limit:
                break
            label = str(node.get("label") or node.get("name") or node.get("id", ""))
            if query_lower not in label.lower():
                continue
            metadata = {
                str(k): str(v)
                for k, v in node.items()
                if k not in {"id", "label", "name", "type", "source_file", "source_location"}
            }
            yield NodeData(
                label=label,
                node_type=str(node.get("type", "Unknown")),
                source_file=self._string_or_none(node.get("source_file")),
                source_location=self._string_or_none(node.get("source_location")),
                metadata=metadata or None,
            )
            count += 1

    def iter_nodes(self) -> Iterator[tuple[str, NodeData]]:
        """Iterate through all nodes exposed by the legacy provider export."""
        for node in self._provider.export_graph().get("nodes", []):
            node_id = str(node.get("id", ""))
            label = str(node.get("label") or node.get("name") or node_id)
            metadata = {
                str(k): str(v)
                for k, v in node.items()
                if k not in {"id", "label", "name", "type", "source_file", "source_location"}
            }
            yield node_id, NodeData(
                label=label,
                node_type=str(node.get("type", "Unknown")),
                source_file=self._string_or_none(node.get("source_file")),
                source_location=self._string_or_none(node.get("source_location")),
                metadata=metadata or None,
            )

    def shortest_path(self, source_id: str, target_id: str) -> list[str] | None:
        paths = self._provider.find_path(source_id, target_id, max_depth=3)
        return paths[0] if paths else None

    def get_stats(self) -> KnowledgeGraphStats:
        stats = self._provider.get_graph_stats()
        node_types: dict[str, int] = {}
        relation_types: dict[str, int] = {}
        export = self._provider.export_graph()

        for node in export.get("nodes", []):
            node_type = str(node.get("type", "Unknown"))
            node_types[node_type] = node_types.get(node_type, 0) + 1

        for link in export.get("links", []):
            relation = str(link.get("relationship", "RELATED_TO"))
            relation_types[relation] = relation_types.get(relation, 0) + 1

        return KnowledgeGraphStats(
            node_count=int(stats.get("nodes", stats.get("node_count", 0))),
            edge_count=int(stats.get("edges", stats.get("edge_count", 0))),
            node_types=node_types,
            relation_types=relation_types,
        )

    def save(self, path: str) -> None:
        payload = self._provider.export_graph()
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self, path: str) -> None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.clear()
        for raw_node in payload.get("nodes", []):
            node_id = str(raw_node.get("id"))
            data = NodeData(
                label=str(raw_node.get("label") or raw_node.get("name") or node_id),
                node_type=str(raw_node.get("type", "Unknown")),
                source_file=self._string_or_none(raw_node.get("source_file")),
                source_location=self._string_or_none(raw_node.get("source_location")),
                metadata={
                    str(k): str(v)
                    for k, v in raw_node.items()
                    if k
                    not in {
                        "id",
                        "label",
                        "name",
                        "type",
                        "source_file",
                        "source_location",
                    }
                }
                or None,
            )
            self.add_node(node_id, data)

        for index, raw_link in enumerate(payload.get("links", [])):
            source = str(raw_link.get("source"))
            target = str(raw_link.get("target"))
            relation = str(raw_link.get("relationship", "RELATED_TO"))
            self.add_edge(
                f"edge_{index}",
                EdgeData(
                    source=source,
                    target=target,
                    relation=relation,
                    confidence=float(raw_link.get("confidence", 0.5)),
                    source_file=self._string_or_none(raw_link.get("source_file")),
                    source_location=self._string_or_none(raw_link.get("source_location")),
                    weight=float(raw_link.get("weight", 1.0)),
                ),
            )

    def clear(self) -> None:
        self._provider.clear()

    @staticmethod
    def _string_or_none(value: Any) -> str | None:
        if value is None or value == "":
            return None
        return str(value)

    def _metadata_to_properties(self, data: NodeData) -> dict[str, Any]:
        properties: dict[str, Any] = dict(data.metadata or {})
        if data.source_file is not None:
            properties["source_file"] = data.source_file
        if data.source_location is not None:
            properties["source_location"] = data.source_location
        return properties

    @staticmethod
    def _edge_properties(data: EdgeData) -> dict[str, Any]:
        properties: dict[str, Any] = {
            "weight": data.weight,
            "confidence": data.confidence,
        }
        if data.source_file is not None:
            properties["source_file"] = data.source_file
        if data.source_location is not None:
            properties["source_location"] = data.source_location
        return properties

    @staticmethod
    def _edge_from_link(source: str, target: str, link: dict[str, Any]) -> EdgeData:
        return EdgeData(
            source=source,
            target=target,
            relation=str(link.get("relationship", "RELATED_TO")),
            confidence=float(link.get("confidence", 0.5)),
            source_file=LegacyKnowledgeGraphAdapter._string_or_none(
                link.get("source_file")
            ),
            source_location=LegacyKnowledgeGraphAdapter._string_or_none(
                link.get("source_location")
            ),
            weight=float(link.get("weight", 1.0)),
        )


class OllamaLLMClientAdapter(ABCLLMClient):
    """Expose an Ollama-style client through the ALP LLM interface."""

    def __init__(self, client: Any):
        self._client = client

    def __getattr__(self, name: str) -> Any:
        return getattr(self._client, name)

    def generate(
        self,
        prompt: str,
        config: LLMConfig | None = None,
        system_prompt: str | None = None,
    ) -> LLMResponse:
        start = time.perf_counter()
        target_config = config or self.get_config()
        try:
            text = self._client.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                model=target_config.model,
                temperature=target_config.temperature,
                max_tokens=target_config.max_tokens,
            )
        except Exception as exc:
            self._raise_llm_error(exc)
        latency_ms = (time.perf_counter() - start) * 1000
        return LLMResponse(
            text=text,
            model=target_config.model,
            finish_reason="stop",
            latency_ms=latency_ms,
        )

    def generate_stream(
        self,
        prompt: str,
        config: LLMConfig | None = None,
        system_prompt: str | None = None,
    ) -> Iterator[str]:
        yield self.generate(prompt, config=config, system_prompt=system_prompt).text

    def embed(self, text: str) -> list[float]:
        try:
            embeddings = self._client.embed([text])
        except Exception as exc:
            self._raise_llm_error(exc)
        return list(embeddings[0]) if embeddings else []

    def list_models(self) -> list[str]:
        try:
            return [str(model.get("name", "")) for model in self._client.list_models()]
        except Exception as exc:
            self._raise_llm_error(exc)

    def is_model_available(self, model: str) -> bool:
        try:
            return bool(self._client.is_model_available(model))
        except Exception as exc:
            self._raise_llm_error(exc)

    def get_config(self) -> LLMConfig:
        return LLMConfig(
            model=str(getattr(self._client, "model_name", "unknown")),
            temperature=float(getattr(self._client, "temperature", 0.1)),
            max_tokens=int(getattr(self._client, "max_tokens", 2048)),
            timeout=float(getattr(self._client, "timeout_seconds", 30.0)),
            base_url=self._string_or_none(getattr(self._client, "base_url", None)),
            api_key=self._string_or_none(getattr(self._client, "api_key", None)),
        )

    @staticmethod
    def _string_or_none(value: Any) -> str | None:
        if value is None or value == "":
            return None
        return str(value)

    @staticmethod
    def _raise_llm_error(exc: Exception) -> None:
        name = exc.__class__.__name__.lower()
        message = str(exc)
        if "connection" in name:
            raise LLMConnectionError(message) from exc
        if "timeout" in name:
            raise LLMTimeoutError(message) from exc
        if "notfound" in name or "modelnotfound" in name:
            raise LLMModelNotFoundError(message) from exc
        if "oom" in name or "outofmemory" in name:
            raise LLMOutOfMemoryError(message) from exc
        raise LLMError(message) from exc


class CLARAFallbackManagerAdapter(ABCFallbackManager):
    """Expose the legacy CLARA fallback manager through the fallback interface."""

    def __init__(self, manager: Any):
        self._manager = manager

    def __getattr__(self, name: str) -> Any:
        return getattr(self._manager, name)

    def should_fallback(
        self,
        reason: FallbackReason,
        config: FallbackConfig | None = None,
    ) -> FallbackResult:
        target_config = config or FallbackConfig()

        if reason == FallbackReason.GPU_UNAVAILABLE:
            fallback_needed = self._manager.get_optimal_device(prefer_gpu=True) != "cuda"
            return FallbackResult(
                should_fallback=fallback_needed,
                target=FallbackTarget.CPU if fallback_needed else FallbackTarget.ERROR,
                reason=reason if fallback_needed else None,
                message="GPU unavailable, using CPU fallback." if fallback_needed else "GPU available.",
            )

        if reason == FallbackReason.MEMORY_INSUFFICIENT:
            fallback_needed = not self.check_memory_availability(
                target_config.memory_threshold_mb
            )
            return FallbackResult(
                should_fallback=fallback_needed,
                target=FallbackTarget.STANDARD_MODE
                if fallback_needed
                else FallbackTarget.ERROR,
                reason=reason if fallback_needed else None,
                message="Insufficient memory for CLARA mode."
                if fallback_needed
                else "Memory is sufficient.",
            )

        if reason == FallbackReason.TIMEOUT:
            fallback_needed = self._manager.should_fallback_to_standard()
            return FallbackResult(
                should_fallback=fallback_needed,
                target=FallbackTarget.STANDARD_MODE
                if fallback_needed
                else FallbackTarget.ERROR,
                reason=reason if fallback_needed else None,
                message="Recent failures suggest standard mode fallback."
                if fallback_needed
                else "No timeout-based fallback needed.",
            )

        return FallbackResult(
            should_fallback=False,
            target=FallbackTarget.ERROR,
            message="No fallback required for this condition.",
        )

    def get_hardware_report(self) -> HardwareReport:
        profile = getattr(self._manager, "hardware_profile", {})
        return HardwareReport(
            has_gpu=bool(profile.get("has_gpu", False)),
            gpu_name=(
                str(profile.get("gpu_name"))
                if profile.get("gpu_name") not in {None, ""}
                else None
            ),
            gpu_memory_mb=int(float(profile.get("gpu_memory_gb", 0.0)) * 1024),
            system_memory_mb=int(float(profile.get("system_memory_gb", 0.0)) * 1024),
            available_models=None,
        )

    def get_performance_recommendations(
        self,
        current_model: str,
        current_mode: str,
    ) -> list[str]:
        _ = current_model, current_mode
        return list(self._manager.get_performance_recommendations())

    def check_memory_availability(
        self,
        required_mb: int,
    ) -> bool:
        report = self.get_hardware_report()
        if report.system_memory_mb and report.system_memory_mb < required_mb:
            return False
        checker = getattr(self._manager, "_check_memory_availability", None)
        if callable(checker):
            return bool(checker())
        return True

    def optimize_settings(
        self,
        target_mode: str,
    ) -> dict[str, str]:
        _ = target_mode
        settings = self._manager.optimize_settings()
        return {str(key): str(value) for key, value in settings.items()}

    def monitor_performance(self) -> dict[str, float]:
        history = getattr(self._manager, "performance_history", [])
        if not history:
            return {
                "latency_ms": 0.0,
                "memory_usage_mb": 0.0,
                "gpu_utilization": 0.0,
            }

        last_entry = history[-1]
        return {
            "latency_ms": float(last_entry.get("duration", 0.0)) * 1000.0,
            "memory_usage_mb": 0.0,
            "gpu_utilization": 0.0,
        }


class ChromaCollectionVectorStoreAdapter(ABCVectorStore):
    """Expose a Chroma collection through the vector store interface."""

    def __init__(
        self,
        collection: Any,
        *,
        client: Any = None,
        collection_name: str | None = None,
    ):
        self.collection = collection
        self.client = client
        self.collection_name = collection_name or getattr(collection, "name", None)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.collection, name)

    def add_texts(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, str]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        doc_ids = ids or [str(uuid.uuid4()) for _ in texts]
        try:
            self.collection.add(
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=doc_ids,
            )
        except Exception as exc:
            raise VectorStoreError(f"Failed to add texts: {exc}") from exc
        return doc_ids

    def search(
        self,
        query_embedding: list[float],
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            raise VectorStoreError(f"Vector search failed: {exc}") from exc
        return self._to_search_results(results)

    def search_by_text(
        self,
        query_text: str,
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=k,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            raise VectorStoreError(f"Text search failed: {exc}") from exc
        return self._to_search_results(results)

    def delete(self, ids: list[str]) -> None:
        try:
            self.collection.delete(ids=ids)
        except Exception as exc:
            raise VectorStoreError(f"Failed to delete ids: {exc}") from exc

    def delete_collection(self) -> None:
        try:
            if self.client is not None and self.collection_name:
                self.client.delete_collection(name=self.collection_name)
                return
            existing = self.collection.get()
            ids = list(existing.get("ids", []))
            if ids:
                self.collection.delete(ids=ids)
        except Exception as exc:
            raise VectorStoreError(f"Failed to delete collection: {exc}") from exc

    def get_collection_stats(self) -> dict[str, int]:
        try:
            count = int(self.collection.count())
        except Exception as exc:
            raise VectorStoreError(f"Failed to get collection stats: {exc}") from exc
        return {"document_count": count}

    def persist(self) -> None:
        return None

    def similarity_search(
        self,
        query: str,
        k: int = 4,
        filter_dict: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        return [
            {
                "page_content": result.text,
                "metadata": result.metadata or {},
                "score": 1.0 - result.score,
            }
            for result in self.search_by_text(
                query_text=query,
                k=k,
                filter_metadata=self._normalize_metadata(filter_dict),
            )
        ]

    @staticmethod
    def _normalize_metadata(
        metadata: dict[str, Any] | None,
    ) -> dict[str, str] | None:
        if metadata is None:
            return None
        return {str(key): str(value) for key, value in metadata.items()}

    def _to_search_results(self, results: dict[str, Any]) -> list[SearchResult]:
        documents = results.get("documents") or [[]]
        metadatas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]
        ids = results.get("ids") or [[]]

        output: list[SearchResult] = []
        for index, text in enumerate(documents[0] if documents else []):
            metadata = (
                self._normalize_metadata(metadatas[0][index])
                if metadatas and metadatas[0]
                else None
            )
            chunk_id = (
                str(ids[0][index])
                if ids and ids[0] and index < len(ids[0])
                else str(index)
            )
            output.append(
                SearchResult(
                    text=str(text),
                    score=float(distances[0][index]) if distances and distances[0] else 0.0,
                    chunk_id=chunk_id,
                    document_id=(metadata or {}).get("source_file"),
                    metadata=metadata,
                )
            )
        return output


class ChromaDBManagerVectorStoreAdapter(ABCVectorStore):
    """Expose ChromaDBManager through the vector store interface."""

    def __init__(self, manager: Any):
        self._manager = manager

    def __getattr__(self, name: str) -> Any:
        return getattr(self._manager, name)

    def add_texts(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, str]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        return self._collection_adapter().add_texts(
            texts=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

    def search(
        self,
        query_embedding: list[float],
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        return self._collection_adapter().search(
            query_embedding=query_embedding,
            k=k,
            filter_metadata=filter_metadata,
        )

    def search_by_text(
        self,
        query_text: str,
        k: int = 4,
        filter_metadata: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        return self._collection_adapter().search_by_text(
            query_text=query_text,
            k=k,
            filter_metadata=filter_metadata,
        )

    def delete(self, ids: list[str]) -> None:
        self._collection_adapter().delete(ids)

    def delete_collection(self) -> None:
        self._collection_adapter().delete_collection()

    def get_collection_stats(self) -> dict[str, int]:
        stats = self._manager.get_collection_stats()
        return {"document_count": int(stats.get("document_count", 0))}

    def persist(self) -> None:
        return None

    def _collection_adapter(self) -> ChromaCollectionVectorStoreAdapter:
        if getattr(self._manager, "collection", None) is None:
            self._manager.initialize_collection()
        collection = getattr(self._manager, "collection", None)
        if collection is None:
            raise VectorStoreError("ChromaDB collection is not initialized")
        return ChromaCollectionVectorStoreAdapter(
            collection,
            client=getattr(self._manager, "client", None),
            collection_name=getattr(self._manager, "collection_name", None),
        )
