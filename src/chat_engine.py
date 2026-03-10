"""
Chat Module for ALP - The Thinker (RAG Pipeline)
Version: 2.0 (Post-Refactoring)
Description: Retrieval-Augmented Generation system for answering questions
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code

Architecture:
- ChatEngine: Main orchestrator class
- Retriever: Vector database retrieval (src/chat/retriever.py)
- Generator: LLM-based answer generation (src/chat/generator.py)
- Prompts: Prompt templates (src/chat/prompts.py)
- Context: Context formatting (src/chat/context.py)
"""

import hashlib
import logging
import os
import time
from typing import Any, Dict, List, Optional

from src.chat.prompts import SYSTEM_PROMPT
from src.chat.retriever import Retriever
from src.chat.generator import Generator, create_generator
from src.perspective.models import ConflictCluster
from src.learning.knowledge_graph import KnowledgeGraphProvider
from src.advisor import Advisor
from src.learning.synthesis_engine import SynthesisEngine
from src.learning.perspective_balancer import PerspectiveBalancer
from src.utils import filter_retrieved_chunks


try:
    from src.perspective import (
        ConfidenceCalculator,
        DomainRegistry,
        MultiPerspectiveResponse,
        PerspectiveExtractor,
        PerspectiveType,
    )
    # Note: The original ConflictCluster was from src.perspective.models,
    # but the new import is from src.knowledge.models.
    # Assuming src.knowledge.models.ConflictCluster is the intended one for the new functionality.
    # If both are needed, they would need to be aliased.
    # from src.perspective.models import ConflictCluster as PerspectiveConflictCluster

    PERSPECTIVE_AVAILABLE = True
except ImportError:
    PERSPECTIVE_AVAILABLE = False


class ChatEngine:
    """
    RAG-based chat engine for ALP.

    This is "The Thinker" - it orchestrates:
    - The Memory (ChromaDB retrieval via Retriever)
    - The Brain (LLM generation via Generator)

    Uses composition pattern with specialized components.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Set up the chat engine with configuration and logging.

        Args:
            config: Configuration dictionary (from config.yaml)
            logger: Logger instance for recording events
        """
        self.config = config
        self.logger = logger
        self.chroma_client: Any = None
        self.collection: Any = None

        rag_config = config.get("rag", {})
        self.retrieval_top_k = rag_config.get("retrieval_top_k", 5)
        self.similarity_threshold = rag_config.get("similarity_threshold", 0.7)
        self.strict_mode = rag_config.get("strict_mode", True)
        self.include_citations = rag_config.get("include_citations", True)

        chroma_config = config.get("chromadb", {})
        self.collection_name = chroma_config.get(
            "collection_name", "alp_knowledge_base"
        )
        self.persist_directory = chroma_config.get(
            "persist_directory", "data/chroma_db"
        )

        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)

        pageindex_config = config.get("pageindex", {})
        self.pageindex_enabled = pageindex_config.get("enabled", False)

        self.retriever = Retriever(config, logger)
        self.generator = create_generator(config, logger)

        # Advisory Engine components (initialized later in initialize_chromadb)
        self.advisor: Optional[Advisor] = None

        self.perspectives_enabled = (
            config.get("features", {}).get("perspectives_enabled", False)
            and PERSPECTIVE_AVAILABLE
        )

        self.perspective_extractor: Optional[Any] = None
        self.conflict_detector: Optional[Any] = None
        self.confidence_calculator: Optional[Any] = None
        self.domain_registry: Optional[Any] = None

        if self.perspectives_enabled:
            self.logger.info("Multi-Perspective mode enabled")
            self._init_perspective_components()

        self.logger.info("ChatEngine initialized")

    def filter_retrieved_chunks(self, question: str, retrieved_chunks: list) -> list:
        """Filter retrieved chunks to find True Sources."""
        return filter_retrieved_chunks(question, retrieved_chunks)

    def initialize(self) -> bool:
        """
        Load the AI model and connect to the knowledge database.

        Returns:
            True if everything loaded successfully, False if something failed
        """
        try:
            if not self._initialize_chromadb():
                return False

            if not self._initialize_llm():
                return False

            self.logger.info("ChatEngine fully initialized")
            return True

        except Exception as e:
            error_msg = f"Error initializing ChatEngine: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def _initialize_chromadb(self) -> bool:
        """Connect to the knowledge database (ChromaDB)."""
        try:
            import chromadb
            from chromadb.config import Settings
        except ImportError:
            self.logger.error("ChromaDB not available")
            return False

        try:
            if not os.path.exists(self.persist_directory):
                self.logger.info(
                    f"ChromaDB directory not found at {self.persist_directory}. Creating it."
                )
                os.makedirs(self.persist_directory, exist_ok=True)

            self.chroma_client = chromadb.PersistentClient(  # type: ignore
                path=self.persist_directory,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )

            self.collection = self.chroma_client.get_or_create_collection(  # type: ignore
                name=self.collection_name
            )

            doc_count = self.collection.count()  # type: ignore

            self.retriever.set_chroma_client(self.chroma_client)
            self.retriever.set_collection(self.collection)

            if self.clara_enabled:
                self.retriever.initialize_deep_collection()

            if self.pageindex_enabled:
                self.retriever.initialize_hierarchical_retriever()

            # Initialize Advisory Mode
            if (
                hasattr(self.retriever, "graph_retriever")
                and self.retriever.graph_retriever
            ):
                kg = self.retriever.kg_provider
                synthesis = SynthesisEngine(kg, self.logger)
                balancer = PerspectiveBalancer(kg, self.logger)
                self.advisor = Advisor(
                    self.config,
                    self.retriever.graph_retriever,
                    synthesis,
                    balancer,
                    self.logger,
                )
                self.logger.info("Advisory Engine initialized")

            self.logger.info(f"ChromaDB connected: {doc_count} documents")
            print(f"[PASS] ChromaDB connected: {doc_count} documents available")

            return True

        except Exception as e:
            error_msg = f"Error connecting to ChromaDB: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def _initialize_llm(self) -> bool:
        """Load the AI language model."""
        if self.generator.is_initialized():
            # Already initialized (e.g., by create_generator auto-detect)
            model_info = self.generator.get_model_info()
            self.device = model_info.get("device") or model_info.get(
                "provider", "unknown"
            )
            self.model_name = model_info.get("model_name", "unknown")
            return True

        result = self.generator.initialize()
        if result:
            model_info = self.generator.get_model_info()
            self.device = model_info.get("device") or model_info.get(
                "provider", "unknown"
            )
            self.model_name = model_info.get("model_name", "unknown")
        return result

    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """Search the knowledge database for information."""
        return self.retriever.retrieve_context(question)

    def retrieve_hierarchical(self, question: str) -> List[Dict[str, Any]]:
        """Retrieve using hierarchical PageIndex retrieval."""
        return self.retriever.retrieve_hierarchical(question)

    def retrieve_deep(
        self, question: str, use_deep: bool = False
    ) -> List[Dict[str, Any]]:
        """Smart retriever for standard and deep collections."""
        return self.retriever.retrieve_deep(question, use_deep)

    def format_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Combine multiple text chunks into one formatted context string."""
        if not chunks:
            return "No relevant information found in the knowledge base."

        context_parts = []
        for idx, chunk in enumerate(chunks, 1):
            content = chunk["content"]
            metadata = chunk["metadata"]

            source_file = metadata.get("source_file", "Unknown")
            page_number = metadata.get("page_number", "Unknown")

            context_parts.append(
                f"[Source {idx}: {os.path.basename(source_file)}, Page {page_number}]\n{content}"
            )

        return "\n".join(context_parts)

    def build_prompt(self, question: str, context: str) -> str:
        """Create instructions for the AI model."""
        prompt = f"""You are a helpful AI assistant that answers questions based ONLY on the provided context.

STRICT RULES:
1. Answer ONLY using information from the context below
2. If the answer is not in the context, respond with: "I don't know based on the provided context."
3. Do not use any external knowledge or make assumptions
4. Be concise and factual
5. Include source references when possible

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

        return prompt

    def generate_answer(self, prompt: str) -> str:
        """Synchronous wrapper for async generation."""
        return self.generator.generate_answer(prompt)

    async def generate_answer_async(self, prompt: str) -> str:
        """Asynchronous answer generation."""
        return await self.generator.generate_answer_async(prompt)

    def ask_question(
        self, question: str, domain: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ask a question based on retrieved knowledge.
        Supports '/advise' prefix to route to the Advisory Engine.
        """
        if not self.generator:
            return {
                "question": question,
                "answer": "Error: ChatEngine not fully initialized.",
                "sources": [],
            }

        if question.strip().lower().startswith("/advise"):
            if not self.advisor:
                return {
                    "question": question,
                    "answer": "Advisory mode is not available (GraphRetriever disabled).",
                    "sources": [],
                }
            claim = question.strip()[7:].strip()
            self.logger.info(f"Routing to Advisory Engine for claim: {claim}")
            adv_result = self.advisor.analyze_decision(claim, domain or "")

            # Format advisory response to match ChatEngine expectations
            tier = adv_result.get("evaluation_tier", "UNKNOWN")
            conclusion = adv_result.get("conclusion", "")
            evidence = adv_result.get("evidence", [])

            formatted_answer = (
                f"[ADVISORY: {tier}]\n{conclusion}\n\nEvidence Points:\n"
                + "\n".join([f"- {e}" for e in evidence])
            )

            return {
                "question": question,
                "answer": formatted_answer,
                "sources": [
                    {
                        "file": "Advisory Engine Synthesis",
                        "page": tier,
                        "similarity": 1.0,
                    }
                ],
                "chunks_used": len(evidence),
                "success": True,
            }

        start_time = time.time()
        self.logger.info(f"Answering question: {question}")
        try:
            if self.pageindex_enabled and self.retriever.hierarchical_retriever:
                retrieved_chunks = self.retrieve_hierarchical(question)
            else:
                retrieved_chunks = self.retrieve_deep(question, use_deep=False)

            if not retrieved_chunks:
                return {
                    "answer": "I don't know based on the provided context. No relevant information was found.",
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                }

            relevant_chunks = filter_retrieved_chunks(question, retrieved_chunks)

            if not relevant_chunks:
                return {
                    "answer": "I don't know based on the provided context. No relevant information was found.",
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                }

            context = self.format_context(relevant_chunks)
            prompt = self.build_prompt(question, context)
            answer = self.generate_answer(prompt)

            sources = []
            for chunk in relevant_chunks:
                metadata = chunk["metadata"]
                source_info = {
                    "file": os.path.basename(metadata.get("source_file", "Unknown")),
                    "page": metadata.get("page_number", "Unknown"),
                    "similarity": chunk["similarity"],
                }
                if source_info not in sources:
                    sources.append(source_info)

            return {
                "answer": answer,
                "sources": sources,
                "chunks_used": len(relevant_chunks),
                "success": True,
            }

        except Exception as e:
            error_msg = f"Error in ask_question: {e}"
            self.logger.error(error_msg)
            return {
                "answer": f"Error: {error_msg}",
                "sources": [],
                "chunks_used": 0,
                "success": False,
            }

    def format_response(self, result: Dict[str, Any]) -> str:
        """Format the answer and sources for display."""
        output = []

        output.append("ANSWER:")
        output.append("-" * 60)
        output.append(result["answer"])
        output.append("")

        if self.include_citations and result["sources"]:
            output.append("SOURCES:")
            output.append("-" * 60)
            for idx, source in enumerate(result["sources"], 1):
                similarity_pct = source["similarity"] * 100
                output.append(
                    f"{idx}. {source['file']} (Page {source['page']}) - Relevance: {similarity_pct:.1f}%"
                )
            output.append("")

        output.append(f"Chunks used: {result['chunks_used']}")

        return "\n".join(output)

    def _init_perspective_components(self) -> None:
        """Initialize perspective-related components."""
        if not PERSPECTIVE_AVAILABLE:
            return

        try:
            self.confidence_calculator = ConfidenceCalculator(self.config, self.logger)
            self.logger.info("Confidence calculator initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize confidence calculator: {e}")

        try:
            self.domain_registry = DomainRegistry(self.config, self.logger)
            self.logger.info("Domain registry initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize domain registry: {e}")

    def retrieve_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
        perspective_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve chunks with perspective metadata filtering."""
        return self.retriever.retrieve_with_perspectives(
            question, domain, perspective_filter
        )

    def _group_by_perspective(
        self, chunks: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group chunks by perspective type."""
        if not PERSPECTIVE_AVAILABLE:
            return {"unclassified": chunks}

        grouped: Dict[str, List[Dict[str, Any]]] = {
            PerspectiveType.PRO.value: [],
            PerspectiveType.CON.value: [],
            PerspectiveType.NEUTRAL.value: [],
            "unclassified": [],
        }

        for chunk in chunks:
            perspective = chunk.get(
                "perspective_type",
                chunk.get("metadata", {}).get("perspective_type", "unclassified"),
            )
            if perspective in grouped:
                grouped[perspective].append(chunk)
            else:
                grouped["unclassified"].append(chunk)

        return {k: v for k, v in grouped.items() if v}

    def _build_synthesis_prompt(
        self,
        question: str,
        grouped_perspectives: Dict[str, List[Dict[str, Any]]],
        conflicts: List[Any],
    ) -> str:
        """Build prompt for multi-perspective synthesis."""
        context_parts = []

        for perspective_type, chunks in grouped_perspectives.items():
            if not chunks:
                continue

            context_parts.append(f"\n=== {perspective_type.upper()} PERSPECTIVE ===")
            for idx, chunk in enumerate(chunks[:3], 1):
                content = chunk.get("content", chunk.get("page_content", ""))
                source = chunk.get("metadata", {}).get("source_file", "Unknown")
                context_parts.append(f"[{perspective_type} {idx}, Source: {source}]")
                context_parts.append(content[:500])

        if conflicts:
            context_parts.append("\n=== IDENTIFIED CONFLICTS ===")
            for conflict in conflicts[:3]:
                context_parts.append(
                    f"- Topic: {conflict.topic} (Pro: {len(conflict.pro_chunks)}, Con: {len(conflict.con_chunks)})"
                )

        context = "\n".join(context_parts)

        prompt = f"""You are a balanced AI assistant providing multi-perspective analysis.

INSTRUCTIONS:
1. Synthesize the different perspectives provided below
2. Acknowledge conflicting viewpoints where they exist
3. Present a balanced view without taking sides
4. Cite sources for each perspective
5. If perspectives conflict, explain both sides fairly

CONTEXT WITH MULTIPLE PERSPECTIVES:
{context}

QUESTION: {question}

Provide a balanced synthesis that acknowledges different viewpoints:

SYNTHESIS:"""

        return prompt

    def ask_question_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Answer a question with multi-perspective analysis."""
        if not self.perspectives_enabled or not PERSPECTIVE_AVAILABLE:
            result = self.ask_question(question)
            return {
                **result,
                "perspectives": {},
                "conflicts": [],
                "confidences": {},
                "dominant_perspective": "neutral",
                "has_conflicts": False,
            }

        try:
            start_time = time.time()

            retrieved_chunks = self.retrieve_with_perspectives(question, domain)

            if not retrieved_chunks:
                return {
                    "question": question,
                    "synthesis": "I don't have enough information for multi-perspective analysis.",
                    "perspectives": {},
                    "conflicts": [],
                    "confidences": {},
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                    "has_conflicts": False,
                    "dominant_perspective": "neutral",
                }

            relevant_chunks = filter_retrieved_chunks(question, retrieved_chunks)
            if not relevant_chunks:
                relevant_chunks = retrieved_chunks[:5]

            grouped_perspectives = self._group_by_perspective(relevant_chunks)

            conflicts = []
            if (
                len(grouped_perspectives.get(PerspectiveType.PRO.value, [])) > 0
                and len(grouped_perspectives.get(PerspectiveType.CON.value, [])) > 0
            ):
                conflicts = self._detect_conflicts_simple(
                    grouped_perspectives, question
                )

            confidences = {}
            for perspective_type, chunks in grouped_perspectives.items():
                if chunks:
                    avg_similarity = sum(
                        c.get("similarity", 0.5) for c in chunks
                    ) / len(chunks)
                    if self.confidence_calculator:
                        source_type = (
                            chunks[0].get("metadata", {}).get("source_type", "unknown")
                        )
                        confidences[perspective_type] = (
                            self.confidence_calculator.calculate(
                                vector_similarity=avg_similarity,
                                source_type=source_type,
                                extraction_quality=0.8,
                                perspective_clarity=0.7,
                            )
                        )
                    else:
                        confidences[perspective_type] = avg_similarity

            synthesis_prompt = self._build_synthesis_prompt(
                question, grouped_perspectives, conflicts
            )
            synthesis = self.generate_answer(synthesis_prompt)

            sources = []
            for chunk in relevant_chunks:
                metadata = chunk.get("metadata", {})
                source_info = {
                    "file": metadata.get("source_file", "Unknown"),
                    "page": metadata.get("page_number", "Unknown"),
                    "similarity": chunk.get("similarity", 0.0),
                    "perspective": chunk.get("perspective_type", "unclassified"),
                }
                if source_info not in sources:
                    sources.append(source_info)

            dominant_perspective = "neutral"
            if confidences:
                dominant_perspective = max(confidences.items(), key=lambda x: x[1])[0]

            elapsed_time = time.time() - start_time

            response = MultiPerspectiveResponse(
                question=question,
                synthesis=synthesis,
                perspectives={
                    k: [
                        {
                            "content": c.get("content", ""),
                            "source": c.get("metadata", {}).get(
                                "source_file", "Unknown"
                            ),
                            "confidence": c.get("similarity", 0.5),
                        }
                        for c in chunks
                    ]
                    for k, chunks in grouped_perspectives.items()
                },
                conflicts=conflicts,
                confidences=confidences,
                sources=sources,
                metadata={
                    "chunks_used": len(relevant_chunks),
                    "processing_time": elapsed_time,
                    "domain": domain,
                },
            )

            return response.to_dict()

        except Exception as e:
            error_msg = f"Error in ask_question_with_perspectives: {e}"
            self.logger.error(error_msg)
            return {
                "question": question,
                "synthesis": f"Error: {error_msg}",
                "perspectives": {},
                "conflicts": [],
                "confidences": {},
                "sources": [],
                "chunks_used": 0,
                "success": False,
                "has_conflicts": False,
                "dominant_perspective": "neutral",
            }

    def _detect_conflicts_simple(
        self,
        grouped_perspectives: Dict[str, List[Dict[str, Any]]],
        question: str,
    ) -> List[Any]:
        """Simple conflict detection based on opposing perspectives."""
        conflicts: List[Any] = []

        if not PERSPECTIVE_AVAILABLE:
            return conflicts

        pro_chunks = grouped_perspectives.get(PerspectiveType.PRO.value, [])
        con_chunks = grouped_perspectives.get(PerspectiveType.CON.value, [])

        if not pro_chunks or not con_chunks:
            return conflicts

        try:
            pro_ids = [c.get("chunk_id", str(i)) for i, c in enumerate(pro_chunks)]
            con_ids = [c.get("chunk_id", str(i)) for i, c in enumerate(con_chunks)]

            cluster_id = hashlib.sha256(f"{question}_conflict".encode()).hexdigest()[
                :12
            ]

            conflict = ConflictCluster(
                cluster_id=f"conflict_{cluster_id}",
                topic=question[:100],
                domain="general",
                pro_chunks=pro_ids,
                con_chunks=con_ids,
                pro_strength=len(pro_chunks) / (len(pro_chunks) + len(con_chunks)),
                con_strength=len(con_chunks) / (len(pro_chunks) + len(con_chunks)),
            )
            conflict.calculate_consensus()
            conflicts.append(conflict)

        except Exception as e:
            self.logger.warning(f"Failed to create conflict cluster: {e}")

        return conflicts

    def format_perspective_response(self, result: Dict[str, Any]) -> str:
        """Format multi-perspective response for display."""
        output = []

        output.append("MULTI-PERSPECTIVE ANALYSIS")
        output.append("=" * 60)
        output.append(result.get("synthesis", "No synthesis available"))
        output.append("")

        perspectives = result.get("perspectives", {})
        if perspectives:
            output.append("PERSPECTIVES:")
            output.append("-" * 60)
            for perspective_type, chunks in perspectives.items():
                if chunks:
                    output.append(f"\n{perspective_type.upper()}:")
                    for i, chunk in enumerate(chunks[:2], 1):
                        output.append(f"  {i}. {chunk.get('source', 'Unknown')}")
            output.append("")

        conflicts = result.get("conflicts", [])
        if conflicts:
            output.append("DETECTED CONFLICTS:")
            output.append("-" * 60)
            for conflict in conflicts:
                topic = conflict.get("topic", "Unknown")
                consensus = conflict.get("consensus_score", 0.5)
                output.append(f"  - {topic} (Consensus: {consensus:.0%})")
            output.append("")

        confidences = result.get("confidences", {})
        if confidences:
            output.append("CONFIDENCE BY PERSPECTIVE:")
            output.append("-" * 60)
            for perspective, confidence in sorted(
                confidences.items(), key=lambda x: x[1], reverse=True
            ):
                bar = "#" * int(confidence * 10)
                output.append(f"  {perspective:12} {bar} {confidence:.0%}")
            output.append("")

        output.append(f"Chunks analyzed: {result.get('chunks_used', 0)}")

        return "\n".join(output)


def create_chat_engine(
    config: Dict[str, Any], logger: logging.Logger
) -> Optional[ChatEngine]:
    """
    Create and set up a ready-to-use chat engine.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        Fully initialized ChatEngine or None if failed
    """
    try:
        engine = ChatEngine(config, logger)

        engine_initialized = engine.initialize()
        if not engine_initialized:
            logger.warning(
                "ChatEngine initialization failed or partially failed. Returning uninitialized engine."
            )

        return engine

    except Exception as e:
        logger.error(f"Error creating ChatEngine: {e}")
        return None


if __name__ == "__main__":
    print("Testing Chat Engine...")

    from src.utils import load_config, setup_logging_advanced

    config = load_config()
    logger = setup_logging_advanced(config)

    engine = create_chat_engine(config, logger)

    if engine:
        print("[PASS] Chat engine created successfully")
    else:
        print("[FAIL] Chat engine creation failed")
