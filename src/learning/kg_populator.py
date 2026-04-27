"""
Knowledge Graph Populator for ALP.

Extracts concepts and relationships from documents using LLM
and populates the knowledge graph (NetworkX).

Usage:
    from src.learning.kg_populator import KnowledgeGraphPopulator

    populator = KnowledgeGraphPopulator(config, logger, generator)
    populator.populate_from_chunks(file_path, chunks)
"""

import logging
from typing import Any, Dict, List, Optional

from src.learning.graph_factory import (
    connect_legacy_knowledge_graph_provider,
    create_legacy_knowledge_graph_provider,
)
from src.learning.graph_contracts import Edge, KnowledgeGraphProvider, Node
from src.learning.fact_extractor import FactExtractor


class KnowledgeGraphPopulator:
    """
    Populates the knowledge graph with concepts extracted from documents.

    Uses FactExtractor to analyze text chunks and add nodes/edges to the graph.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        logger: logging.Logger,
        generator: Any = None,
    ):
        self.config = config
        self.logger = logger
        self.generator = generator
        self.kg_provider: Optional[KnowledgeGraphProvider] = None
        self.fact_extractor: Optional[FactExtractor] = None
        self._initialized = False

    def _init_provider(self) -> bool:
        """Initialize the knowledge graph provider."""
        if self._initialized:
            return self.kg_provider is not None

        try:
            self.kg_provider = connect_legacy_knowledge_graph_provider(
                create_legacy_knowledge_graph_provider(self.config, self.logger)
            )

            if self.generator:
                self.fact_extractor = FactExtractor(self.generator, self.logger)

            self._initialized = True
            self.logger.info("Knowledge graph populator initialized")
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize KG provider: {e}")
            return False

    def get_provider(self) -> Optional[KnowledgeGraphProvider]:
        """Get or initialize the KG provider."""
        if not self._initialized:
            self._init_provider()
        return self.kg_provider

    def populate_from_chunks(
        self,
        file_path: str,
        chunks: List[Any],
        source_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, int]:
        """
        Populate the knowledge graph from document chunks.

        Args:
            file_path: Path to the source file
            chunks: List of text chunks (Document objects or strings)
            source_metadata: Optional metadata about the source

        Returns:
            Dictionary with 'nodes_added' and 'edges_added' counts
        """
        if not self._init_provider():
            self.logger.warning(
                "Could not initialize KG provider, skipping graph population"
            )
            return {"nodes_added": 0, "edges_added": 0}

        if not self.fact_extractor:
            self.logger.warning(
                "No fact extractor available, skipping graph population"
            )
            return {"nodes_added": 0, "edges_added": 0}

        nodes_added = 0
        edges_added = 0

        meta = source_metadata or {}
        meta["file_path"] = file_path

        for i, chunk in enumerate(chunks):
            try:
                if hasattr(chunk, "page_content"):
                    text = chunk.page_content
                    chunk_meta = {**meta, **(chunk.metadata or {})}
                else:
                    text = str(chunk)
                    chunk_meta = meta

                if len(text.strip()) < 50:
                    continue

                result = self.fact_extractor.extract_facts(
                    text=text[:4000], source_metadata=chunk_meta
                )

                for node in result.get("nodes", []):
                    if isinstance(node, Node):
                        if self.kg_provider.add_node(node):
                            nodes_added += 1
                    elif isinstance(node, dict):
                        kg_node = Node(
                            id=node.get("id", f"concept_{i}"),
                            label=node.get("label", "Unknown"),
                            type=node.get("type", "Concept"),
                            properties=node.get("properties", {}),
                        )
                        if self.kg_provider.add_node(kg_node):
                            nodes_added += 1

                for edge in result.get("edges", []):
                    if isinstance(edge, Edge):
                        if self.kg_provider.add_edge(edge):
                            edges_added += 1
                    elif isinstance(edge, dict):
                        kg_edge = Edge(
                            source_id=edge.get("source_id", ""),
                            target_id=edge.get("target_id", ""),
                            relationship=edge.get("relationship", "RELATED_TO"),
                            properties=edge.get("properties", {}),
                        )
                        if self.kg_provider.add_edge(kg_edge):
                            edges_added += 1

            except Exception as chunk_error:
                self.logger.warning(f"Error processing chunk {i}: {chunk_error}")
                continue

        self.logger.info(
            f"Graph population complete: {nodes_added} nodes, {edges_added} edges added"
        )

        self._save_graph()

        return {"nodes_added": nodes_added, "edges_added": edges_added}

    def _save_graph(self):
        """Save the graph to disk if supported."""
        if self.kg_provider and hasattr(self.kg_provider, "disconnect"):
            try:
                self.kg_provider.disconnect()
                self.logger.info("Knowledge graph saved to disk")
            except Exception as e:
                self.logger.warning(f"Could not save graph: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get knowledge graph statistics."""
        if not self._init_provider():
            return {"connected": False, "nodes": 0, "edges": 0}

        try:
            return self.kg_provider.get_graph_stats()
        except Exception as e:
            self.logger.warning(f"Could not get graph stats: {e}")
            return {"connected": False, "error": str(e)}


def create_kg_populator(
    config: Dict[str, Any],
    logger: logging.Logger,
    generator: Any = None,
) -> KnowledgeGraphPopulator:
    """Factory function to create a KnowledgeGraphPopulator."""
    return KnowledgeGraphPopulator(config, logger, generator)
