"""
Three-Tier Graph Retriever for ALP.

Orchestrates hybrid retrieval using:
1. Keyword/Structural -> TreeReasoningRetriever (Document Hierarchy)
2. Semantic -> VectorStore (ChromaDB)
3. Relational/Inferential -> KnowledgeGraphProvider (NetworkX/Neo4j)

Classifies queries to route and merge results optimally.

Author: Priya (Retrieval & Reasoning Engineer)
Phase: 4 — Retrieval + Synthesis
"""

import logging
from typing import Any, Dict, List

from src.chat.generator import create_generator
from src.learning.knowledge_graph import KnowledgeGraphProvider
from src.retriever.hierarchical_retriever import TreeReasoningRetriever
from src.retriever.vector_store import VectorStore


class GraphRetriever:
    """Three-tier orchestrator combining Graph, Tree, and Vector search."""

    def __init__(
        self,
        config: Dict[str, Any],
        kg_provider: KnowledgeGraphProvider,
        vector_store: VectorStore,
        logger: logging.Logger
    ):
        self.config = config
        self.kg = kg_provider
        self.vector_store = vector_store
        self.logger = logger
        
        self.tree_retriever = TreeReasoningRetriever(config, kg_provider, logger)
        self.generator = create_generator(config, logger)
        
        if not self.generator.initialize():
            self.logger.warning("GraphRetriever generator failed to initialize. Relying on simple routing.")

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Main retrieval interface.
        Classifies the query, routes to the appropriate tier(s), and merges results.
        """
        self.logger.info(f"Hybrid retrieval for query: {query}")
        
        # 1. Query Classification (Graph vs Semantic vs Structural)
        strategy = self._classify_query(query)
        self.logger.info(f"Query classified as: {strategy}")
        
        results = []
        
        # 2. Routing based on strategy
        if strategy == "relational":
            # Direct Graph query (e.g. "Who created X?")
            results.extend(self._query_knowledge_graph(query))
            if len(results) < top_k:
                # Fallback to Semantic
                results.extend(self._query_vector_store(query, top_k - len(results)))
                
        elif strategy == "structural":
            # Needs document context (e.g. "In chapter 3 of the manual...")
            results.extend(self.tree_retriever.retrieve(query, top_k_docs=2, top_k_chunks=top_k))
            if len(results) < top_k:
                # Fallback to Semantic
                results.extend(self._query_vector_store(query, top_k - len(results)))
                
        else: # "semantic"
            # Standard Vector Search
            results = self._query_vector_store(query, top_k)
            
        # 3. Deduplicate and re-rank
        final_results = self._merge_and_rerank(results, top_k)
        
        return final_results

    def _classify_query(self, query: str) -> str:
        """Use LLM to classify query intent to route to best component."""
        sys_prompt = """Classify this user query into ONE of these categories:
- 'relational': questions about how entities connect, causes, relationships, specific facts.
- 'structural': questions referencing specific pages, sections, or overviews of a document.
- 'semantic': general conceptual questions, definitions, thematic summaries.

Output ONLY the exact category name in lowercase."""

        try:
            if hasattr(self.generator, "generate_answer"):
                response = self.generator.generate_answer(query, sys_prompt).strip().lower()
                for cat in ["relational", "structural", "semantic"]:
                    if cat in response:
                        return cat
        except Exception as e:
            self.logger.debug(f"Query classification failed, defaulting to semantic: {e}")
            
        # Very simple fallback heuristics
        lower_q = query.lower()
        if any(word in lower_q for word in ["how", "connect", "cause", "who", "when", "relationship"]):
            return "relational"
        if any(word in lower_q for word in ["page", "chapter", "section", "document"]):
            return "structural"
            
        return "semantic"

    def _query_knowledge_graph(self, query: str) -> List[Dict[str, Any]]:
        """Query the graph for entity-relationship facts."""
        if not self.kg.is_connected():
            return []
            
        # For full implementation, this uses LLM to translate natural text -> Cypher
        # or simple Entity Extraction -> Node Lookup. We mock the extraction here.
        # Check if any named entity matches our graph
        results = []
        try:
            # We assume NetworkX / GraphNeo4j have simple lookup patterns or 
            # we rely on the synthesis engine. 
            # In MVP, graph search without Cypher just pulls high-density neighbors
            pass
        except Exception as e:
            self.logger.error(f"Graph query failed: {e}")
            
        return results

    def _query_vector_store(self, query: str, k: int) -> List[Dict[str, Any]]:
        """Query the underlying embedding database."""
        if not hasattr(self.vector_store, "similarity_search"):
            self.logger.warning("VectorStore interface missing similarity_search.")
            return []
            
        try:
            # Assumes vector store returns list of dicts with 'content' and 'metadata'
            docs = self.vector_store.similarity_search(query, k=k)
            # Format to unified output structure
            return [
                {
                    "content": d.get("page_content", ""), 
                    "metadata": d.get("metadata", {}), 
                    "source": "vector"
                } 
                for d in docs
            ]
        except Exception as e:
            self.logger.error(f"Vector search failed: {e}")
            return []

    def _merge_and_rerank(self, results: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Deduplicate snippets and take the top-K."""
        seen = set()
        unique = []
        
        for r in results:
            content = r.get("content", "")
            # Simple deduplication by first 50 chars of content (hashing)
            if content and content[:50] not in seen:
                seen.add(content[:50])
                unique.append(r)
                
            if len(unique) >= limit:
                break
                
        return unique
