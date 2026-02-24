# ALP Master Plan v3: Neuro-Symbolic Domain Expert

> **What ALP is**: An AI that studies a domain like a human expert -- and shows its work.
> **What ALP is NOT**: a chatbot, a search engine, or a fine-tuned SLM.

**Constraints**: Fully offline. Privacy-first. One domain brilliantly. User brings sources.

---

## Core Architecture Principles

### 1. Facts Are Stored Without Judgment

Content is ingested as neutral facts. No chunk is pre-labeled pro/con/neutral. Evaluation happens on-demand against specific claims at query time.

### 2. Claim-Relative Reasoning

The same fact can support one claim and contradict another. Classification is `fact + claim + reasoning = verdict`, never `text = label`.

### 3. Three-Tier Confidence

Every statement ALP makes is tagged:

- **Evidence-based** -- directly supported by a source, with citation
- **Inferred** -- derived by graph reasoning (A to B to C), chain cited
- **Unknown** -- no evidence exists, explicitly flagged

### 4. Privacy-First Source Acquisition

ALP never touches the internet. It generates search recommendations; the user downloads sources and drops them locally. All processing is fully offline.

### 5. Knowledge Synthesis (Not Just Retrieval)

ALP follows relationship chains in the knowledge graph to generate novel insights that exist in no single source.

### 6. Swappable Architecture ("Tyre Swap" Principle)

Every component sits behind a provider interface. Swapping a technology means writing one adapter class. Nothing else in the system changes.

| Component | Interface | Current Implementation | Swap by... |
|---|---|---|---|
| LLM | `generate(prompt) -> text` | Ollama | Change config (dLLMs, new models) |
| Embeddings | `embed(text) -> vector` | Nomic via Ollama | Change config |
| Vector DB | `VectorStoreProvider` | ChromaDB | Write new adapter (e.g., LanceDB) |
| Knowledge Graph | `KnowledgeGraphProvider` | Neo4j / NetworkX | Write new adapter |
| Database | SQLAlchemy ORM | SQLite | Change connection string |
| Agent Framework | Tool functions (pure Python) | LangGraph | Rewire tools (tools survive) |

> **dLLM readiness**: When local diffusion LLMs (e.g., Mercury 2 from InceptionLabs) become available as local runners, ALP is ready. Change `config.yaml` provider/model and write one small adapter with the same `generate(prompt) -> text` interface. No other file in the system changes.

### 7. Domain Isolation

Each domain is a separate namespace. Knowledge graphs, document trees, and vector collections are isolated per domain. The system enforces one active domain at a time in v1. The user can create multiple domains but must switch between them. Cross-domain reasoning is not supported in v1 -- it is a v2 feature.

**Implementation**:

- Knowledge graph: each node carries a `domain` field. All queries filter by active domain.
- Vector store: one ChromaDB collection per domain (e.g., `defi_chunks`, `law_chunks`).
- Document trees: stored in `data/document_trees/{domain}/`.
- Config: `active_domain` field in config. Only one domain is active at a time.

### 8. Graceful Failure

Every component has a defined failure mode. The system never crashes silently and never hallucinates because of a failure. If a component fails, the user is told what happened and what to do.

---

## Technology Stack (Validated Feb 2026)

| Layer | Technology | Why |
|---|---|---|
| **Orchestration** | LangGraph StateGraph | Stateful cyclic agent loops with human-in-the-loop |
| **LLM** | Ollama + Llama3:8b (GPU) / Phi3:mini (CPU) | Best offline LLM runner, model-agnostic |
| **Embeddings** | Nomic Embed Text V2 (via Ollama) | Superior accuracy, 8k context, 100+ languages |
| **Vector DB** | ChromaDB | Mature, offline, already integrated |
| **Hierarchical Retrieval** | PageIndex (LLM tree reasoning) | Structure-preserving, reasoning-based, 98.7% on FinanceBench |
| **Knowledge Graph** | Neo4j (Docker) + NetworkX fallback | Persistent graph with Cypher queries |
| **Backend API** | FastAPI | Existing, stable |
| **Database** | SQLAlchemy + SQLite | Existing, stable |

---

## Phase Overview

| Phase | What It Delivers | Dimensions |
|---|---|---|
| **Phase 1**: Foundation | Ollama LLM + Nomic embeddings + config | Model quality (1->9) |
| **Phase 2**: Knowledge Graph | Neo4j graph + fact extraction + storage + document trees | Knowledge structure (2->9) |
| **Phase 3**: Agent Loop | LangGraph orchestrator wiring all components | Autonomous discovery (4->9) |
| **Phase 4**: Retrieval + Synthesis | Three-tier retrieval + graph reasoning + novel insights | Domain mastery (2->9) |
| **Phase 5**: Evaluation + Readiness | Claim-based evaluation + domain readiness scoring | Learning evaluation (3->9) |
| **Phase 6**: Advisory Mode | On-demand claim evaluation + decision analysis | Active advisory (0->9), Decision support (2->9) |
| **Phase 7**: User Interaction + Continuous Learning | Corrections, learning from questions, scheduler, incremental updates | Continuous learning (1->9) |
| **Phase 8**: Integration + Demo | End-to-end DeFi domain demo + frontend | Polish |

---

## Phase 1: Foundation -- Ollama + Embeddings

> Every subsequent phase depends on a capable, instruction-following LLM.

### [NEW] [ollama_client.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/chat/ollama_client.py)

Ollama HTTP integration client:

- `generate(prompt, system_prompt, model, temperature, max_tokens)` -- instruction-following generation
- `chat(messages, model)` -- multi-turn conversation
- `embed(texts, model)` -- batch embedding via Nomic Embed Text
- `health_check()` -- connection verification
- `list_models()` -- available model discovery
- Auto-retry with exponential backoff
- Streaming support (yields tokens for real-time UI)
- Configurable base URL, timeout, model name

### [MODIFY] [generator.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/chat/generator.py)

- Add `OllamaGenerator` class using `ollama_client`
- Factory function: `create_generator(config)` -> Ollama or Legacy
- Keep `Generator` as `LegacyGenerator` (DialoGPT fallback)
- `OllamaGenerator.generate_answer_async(prompt, system_prompt)`

### [MODIFY] [config.yaml](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/config.yaml)

```yaml
llm:
  provider: ollama
  model_name: llama3:8b        # or phi3:mini for low-RAM
  base_url: http://localhost:11434
  temperature: 0.1
  max_tokens: 2048
  timeout_seconds: 120
  system_prompt: |
    You are a domain expert reasoning system. You analyze evidence,
    follow logical chains, and clearly distinguish between what you
    know from sources, what you infer, and what you don't know.

embeddings:
  provider: ollama
  model_name: nomic-embed-text
  fallback_model: sentence-transformers/all-MiniLM-L6-v2

domain:
  active: defi
  isolation: strict  # one domain at a time
```

### [MODIFY] [chat_engine.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/chat_engine.py)

- Use `create_generator(config)` factory
- Upgrade prompt templates for instruction-following format
- Support system prompts (Ollama's `/api/generate` format)

### Error Handling

- Ollama not running: clear error message with install instructions. System refuses to start without LLM.
- Model not pulled: auto-detect missing model, show `ollama pull` command.
- Out of memory: detect OOM, suggest switching to smaller model in config.
- Timeout: configurable timeout with retry. After 3 retries, report failure to user.

### Verification

```bash
ollama pull llama3:8b && ollama pull nomic-embed-text
python -c "from src.chat.ollama_client import OllamaClient; c = OllamaClient(); print(c.generate('Explain DeFi in one sentence'))"
python -m pytest tests/ -x --timeout=60
```

---

## Phase 2: Knowledge Graph -- Facts Without Judgment

> The graph stores facts as neutral nodes. No pre-classification. Evaluation is always on-demand.

### [NEW] [knowledge_graph.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/knowledge_graph.py)

Core knowledge graph with provider abstraction:

**Node types**:

- `Concept` -- a named idea ("multisig governance", "yield farming")
- `Fact` -- a specific claim from a source, with citation
- `Entity` -- a named thing ("Protocol X", "Ethereum")
- `Metric` -- a quantitative data point ("APY: 12%", "TVL: $500M")
- `Uncertainty` -- an explicit record of "we looked for knowledge about X but found nothing." Tracked so the system can: (a) tell the user what it does not know, (b) generate targeted search recommendations to fill the gap, (c) distinguish "no evidence found" from "never searched for this."

All nodes carry a `domain` field for isolation.

**Edge types**:

- `relates_to`, `depends_on`, `is_part_of`, `is_example_of`
- `measured_by` (Entity -> Metric)
- `inferred_from` (marks chains of reasoning, not direct evidence)

**Key design**: No `supports` or `contradicts` edges at storage time. Those are computed on-demand by the Synthesis Engine (Phase 4).

**Interface** (provider-agnostic):

```python
class KnowledgeGraphProvider(ABC):
    def add_node(self, node_type, name, properties, source_citation, domain) -> str
    def add_edge(self, from_id, to_id, relation_type, evidence) -> str
    def add_uncertainty(self, concept, domain, searched_queries) -> str
    def get_neighborhood(self, node_id, depth=2) -> SubGraph
    def query_by_concept(self, concept_name, domain) -> List[Node]
    def get_domain_concepts(self, domain) -> List[Node]
    def get_uncertainties(self, domain) -> List[Uncertainty]
    def find_paths(self, from_concept, to_concept) -> List[Path]
    def get_statistics(self, domain) -> Dict
    def export_graph(self, domain) -> Dict
    def import_graph(self, data: Dict)
```

### [NEW] [vector_store.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/retriever/vector_store.py)

Provider interface for vector storage -- makes ChromaDB swappable:

```python
class VectorStoreProvider(ABC):
    def add_documents(self, ids, texts, embeddings, metadatas) -> None
    def query(self, query_embedding, top_k, filters=None) -> List[Result]
    def delete(self, ids) -> None
    def count() -> int
    def list_collections() -> List[str]
```

`ChromaDBProvider(VectorStoreProvider)` -- wraps existing ChromaDB code.
One collection per domain for isolation.

### [NEW] [graph_neo4j.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/graph_neo4j.py)

`Neo4jGraphProvider(KnowledgeGraphProvider)` -- primary, for Docker users:

- Connects to local Neo4j (Docker or Desktop)
- Uses Cypher for multi-hop queries
- Persistent across restarts

### [NEW] [graph_networkx.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/graph_networkx.py)

`NetworkXGraphProvider(KnowledgeGraphProvider)` -- fallback, for no-Docker users:

- In-memory NetworkX graph, serialized to `data/knowledge_graph_{domain}.json`
- Same interface, simpler queries
- Auto-save on every write

### [NEW] [fact_extractor.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/fact_extractor.py)

Uses Ollama LLM to extract neutral facts from processed text:

- Input: text chunk + source metadata
- Output: list of structured facts (see Appendix A for exact prompt)
- No pro/con/neutral classification -- facts only
- Batch processing with deduplication against existing graph
- **Output validation**: every LLM response is validated against expected JSON schema. Malformed outputs are logged and retried once. If retry fails, chunk is marked as "extraction_failed" and skipped. User can see failed chunks in the processing report.

### [MODIFY] [learning_processor.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/learning_processor.py)

- After chunking + embedding, call `FactExtractor.extract(chunks)`
- Feed extracted facts into `KnowledgeGraph.add_node()` and `add_edge()`
- Replace URL placeholder with real local file extraction (PDF/audio/video)
- Wire to existing ingestion system (`src/ingestion/`) for format handling
- After extraction, call `DocumentTreeBuilder.build(document)` to create hierarchical tree index

### [NEW] [document_tree_builder.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/retriever/document_tree_builder.py)

Builds the hierarchical document tree that enables real PageIndex retrieval:

1. **Parse document structure** -- detect headings, sections, subsections, numbered clauses from PDF layout
2. **Build tree** -- each node represents a section with: title, level, page range, raw text
3. **Generate summaries** -- LLM summarizes each node (bottom-up: leaves first, then parents)
4. **Store tree** -- serialize to JSON, one tree per source document

```python
class DocumentTreeBuilder:
    def build(self, document_path, extracted_text, metadata) -> DocumentTree:
        """Parse structure and build hierarchical tree with LLM summaries."""
    
    def parse_structure(self, text) -> List[Section]:
        """Detect headings, sub-headings, numbered clauses, paragraphs."""
    
    def summarize_tree(self, tree: DocumentTree) -> DocumentTree:
        """LLM generates a summary for each node, bottom-up."""

class DocumentTree:
    root: TreeNode
    source_id: str
    source_path: str
    
class TreeNode:
    title: str
    level: int           # 0=document, 1=chapter, 2=section, 3=subsection...
    summary: str         # LLM-generated summary of this section
    content: str         # Raw text of this section
    page_range: tuple    # (start_page, end_page)
    children: List[TreeNode]
```

Trees are stored in `data/document_trees/{domain}/` as JSON files. One tree per ingested document.

**Fallback for unstructured documents**: If the parser cannot detect headings (scanned PDFs, flat text files), the builder creates a flat tree with one node per page. Summaries are still generated. The system works -- it is just less precise for navigation.

### Error Handling

- Neo4j not running: auto-detect, fall back to NetworkX with a warning. No data loss.
- PDF extraction fails (scanned, corrupted): log the file, report to user, skip. Do not crash.
- Fact extractor produces invalid JSON: retry once with stricter prompt. If still fails, mark chunk as failed, continue with rest.
- Document tree builder cannot detect structure: fall back to flat tree (one node per page).
- Disk full during tree serialization: catch, report, do not corrupt existing data.

### Verification

```bash
docker run -d -p 7474:7474 -p 7687:7687 neo4j:community  # Or skip for NetworkX
python -m pytest tests/test_knowledge_graph.py -v
python -m pytest tests/test_document_tree.py -v
python -m pytest tests/test_fact_extractor_quality.py -v  # See Appendix C
# Test: ingest PDF -> verify graph has concepts, facts, and edges
# Test: ingest structured PDF -> verify document tree has correct hierarchy and summaries
# Test: ingest scanned PDF -> verify fallback to flat tree works
```

---

## Phase 3: Agent Loop -- LangGraph Orchestrator

> The conductor that ties all components into an autonomous learning cycle.

### [NEW] [agent_graph.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/agent_graph.py)

LangGraph `StateGraph` defining the learning cycle:

```
                    +------------------+
                    |   Set Goal       | <-- User input
                    +--------+---------+
                             |
                             v
                    +------------------+
                    |  Decompose Goal  | <-- LLM generates sub-topics +
                    |                  |     search recommendations
                    +--------+---------+
                             |
                             v
                    +------------------+
                    |  Recommend       | --> OUTPUT: "Search for these
                    |  Sources         |     topics on arXiv/YouTube/..."
                    +--------+---------+     (user downloads manually)
                             |
                             v
                    +------------------+
                    |  Await Sources   | <-- Watches data/new_books/
                    +--------+---------+
                             |
                             v
                    +------------------+
                    |  Process +       | <-- Extract text -> chunk ->
                    |  Extract Facts   |     embed -> extract facts ->
                    |                  |     build graph + tree
                    +--------+---------+
                             |
                             v
                    +------------------+
                    |  Assess          | <-- Graph completeness,
                    |  Readiness       |     concept coverage
                    +--------+---------+
                             |
                             v
                    +-------------------+
                    |  Ready?           |
                    |  Gaps found?      |--No--> Generate targeted
                    +--------+----------+        recommendations -> loop
                             | Yes
                             v
                    +------------------+
                    |  Goal Complete   | --> Advisory mode available
                    +------------------+
```

**State schema**:

```python
class LearningState(TypedDict):
    goal_id: str
    goal_description: str
    domain: str
    sub_topics: List[str]
    search_recommendations: List[str]
    processed_sources: List[str]
    failed_sources: List[str]  # Sources that failed processing
    graph_statistics: Dict
    readiness_score: float
    knowledge_gaps: List[str]
    status: str  # "decomposing" | "awaiting_sources" | "processing" | "evaluating" | "complete" | "error"
    error_log: List[str]  # Accumulated errors during this learning cycle
```

**Tool nodes** (existing code wrapped as LangGraph tools):

- `decompose_goal` -> `GoalDecomposer` (Ollama-powered)
- `generate_recommendations` -> LLM generates privacy-safe search suggestions
- `process_sources` -> `LearningProcessor` + `FactExtractor`
- `assess_readiness` -> `DomainReadiness` (Phase 5)

### [MODIFY] [goal_decomposer.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/goal_decomposer.py)

- Replace DialoGPT-based decomposition with Ollama
- Generate: sub-topics, key concepts, prerequisite knowledge
- **Generate multi-perspective search recommendations**:
  - Advocate searches ("Find evidence supporting...")
  - Critical searches ("Find critiques of..., failures of...")
  - Foundational searches ("Find definitions and fundamentals of...")
- Domain-aware strategies (technical vs. legal vs. financial)

### [NEW] [api/routers/learning_router.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/api/routers/learning_router.py)

- `POST /api/learning/goals` -- create a learning goal (enforces single active domain)
- `GET /api/learning/goals` -- list goals with status
- `GET /api/learning/goals/{id}/recommendations` -- get search recommendations
- `GET /api/learning/goals/{id}/status` -- learning progress + graph stats + error log
- `POST /api/learning/goals/{id}/process` -- trigger processing of new sources

### Error Handling

- Goal decomposition fails (LLM timeout): retry with shorter goal description. If still fails, report to user.
- Source processing partially fails: continue with remaining sources. Report which sources failed and why.
- State corruption: LangGraph checkpoints state. On failure, resume from last checkpoint, not from scratch.

### Verification

```bash
python -m pytest tests/test_agent_graph.py -v
# E2E: Create goal -> get recommendations -> drop PDF -> process -> verify graph
# Test: One source fails during batch -> verify remaining sources still process
```

---

## Phase 4: Retrieval + Synthesis Engine

> Three-tier retrieval and graph-based reasoning to produce knowledge that exists in no single source.

### [NEW] [synthesis_engine.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/synthesis_engine.py)

The reasoning core that turns a knowledge graph into expert-level insights:

**Chain Reasoning** (A->B->C):

```python
def find_inference_chains(self, concept_a: str, concept_b: str) -> List[Chain]:
    """Find all paths connecting two concepts in the graph.
    Each chain becomes a potential inference with confidence
    inversely proportional to chain length."""
```

**Pattern Detection**:

```python
def detect_patterns(self, domain: str) -> List[Pattern]:
    """Find structural patterns: concepts that share the same
    relationship type with multiple others.
    E.g., 'Three protocols all failed due to oracle manipulation'
    -> this is a systemic pattern, not a coincidence."""
```

**Gap Identification**:

```python
def find_knowledge_gaps(self, domain: str) -> List[Gap]:
    """Find expected-but-missing relationships.
    E.g., 'Every lending protocol has an audit EXCEPT Protocol X'
    -> the absence itself is an insight."""
```

**Contradiction Discovery**:

```python
def find_contradictions(self, domain: str) -> List[Contradiction]:
    """Find facts from different sources that logically conflict.
    E.g., Source A says 'APY is sustainable' but Source B's data
    shows it requires infinite growth."""
```

**Confidence Calculation**:

```python
def calculate_confidence(self, chain: Chain) -> Confidence:
    """
    Direct evidence (1 source):           HIGH
    Corroborated (2+ sources):            VERY HIGH
    1-hop inference (A->B):               MEDIUM
    2-hop inference (A->B->C):            LOW
    3+ hop inference:                     VERY LOW
    Contradicted by other evidence:       CONFLICT
    """
```

### [REWRITE] [hierarchical_retriever.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/retriever/hierarchical_retriever.py)

The current implementation (vector search + metadata filter) is not real PageIndex. Replace entirely with LLM tree reasoning:

```python
class TreeReasoningRetriever:
    def retrieve(self, query: str, domain: str) -> List[RetrievalResult]:
        """LLM navigates document trees to find relevant sections.
        
        1. Load all document trees for this domain
        2. LLM reads top-level summaries of all documents
        3. LLM picks most relevant documents (top 3)
        4. For each, LLM reads section summaries and picks relevant sections
        5. LLM drills down to subsections until reaching leaf content
        6. Returns the content with full path: Document > Chapter > Section > Paragraph
        
        Each result includes the reasoning path -- fully traceable.
        """
```

**Why this is different from the old code**:

- Old: vector similarity search with metadata filter (still "vibe matching")
- New: LLM reads summaries and reasons about which section answers the question
- Old: needs embeddings for every chunk
- New: no embeddings needed -- the tree IS the index
- Old: "similar words" = relevant
- New: "logically answers the question" = relevant

### [NEW] [graph_retriever.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/retriever/graph_retriever.py)

Three-tier hybrid retrieval combining all three strategies:

```
Query comes in
      |
      v
  Classify query type (via LLM or heuristics)
      |
      +---> Structured query ("What does Section 4.2 say?")
      |         --> TreeReasoningRetriever (PageIndex)
      |
      +---> Concept query ("What is yield farming?")
      |         --> Vector search (ChromaDB)
      |
      +---> Relationship query ("How does X relate to Y?")
      |         --> Graph traversal (Neo4j/NetworkX)
      |
      +---> Complex query (combines above)
      |         --> All three, merge + re-rank
      v
  Merge results, deduplicate, re-rank by relevance + confidence
```

| Tier | Best for | Example |
|---|---|---|
| **PageIndex (Tree Reasoning)** | Structured documents, section-specific questions, legal/medical precision | "What does clause 7.3 say about liability?" |
| **Vector (ChromaDB)** | Broad concept queries, general knowledge | "Explain yield farming" |
| **Graph (Neo4j)** | Relationship and synthesis queries | "How does impermanent loss relate to market volatility?" |

### [MODIFY] [retriever.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/chat/retriever.py)

- Upgrade to three-tier retrieval orchestrator
- Integrate rewritten `TreeReasoningRetriever` (real PageIndex) as Tier 1
- Add `retrieve_with_graph()` using graph traversal as Tier 3
- Add query classification to route to the best tier (or combine all)
- Keep fallback chain: Graph -> PageIndex -> Vector -> empty result

### Error Handling

- Tree reasoning fails (LLM error mid-navigation): fall back to vector search for that query.
- Graph traversal returns too many paths: limit to top 10 shortest paths. Warn user if graph is too dense.
- No results from any tier: return empty with explicit message "No relevant information found in current knowledge."
- Query classification uncertain: use all three tiers and merge.

### Verification

```bash
python -m pytest tests/test_synthesis_engine.py -v
python -m pytest tests/test_tree_retriever.py -v
# Test: Ingest a structured PDF -> verify tree is built with correct hierarchy
# Test: Query "What does Section 3 say about X" -> verify TreeReasoner finds it
# Test: Query "Explain X" -> verify vector search handles it
# Test: Contradicting facts from 2 sources -> verify conflict is detected
```

---

## Phase 5: Evaluation + Domain Readiness

> The system knows what it knows, what it does not know, and how confident it should be.

### [MODIFY] [evaluator.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/evaluator.py)

- Replace LLM calls with Ollama
- Add graph-based question generation:
  - "What is the relationship between X and Y?" (tests graph understanding)
  - "What can you infer about Z based on your knowledge of X and Y?" (tests synthesis)
- Rubric-based scoring via LLM (not keyword matching)

### [NEW] [domain_readiness.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/domain_readiness.py)

```python
class DomainReadiness:
    def assess(self, domain: str) -> ReadinessReport:
        """Returns:
        - concept_coverage: % of expected concepts with facts
        - source_diversity: number of independent sources
        - graph_connectivity: avg edges per concept
        - inference_depth: max useful chain length
        - knowledge_gaps: specific missing areas
        - overall_readiness: 0-100 score
        - recommendation: "ready to advise" | "needs more sources"
        """
```

### [NEW] [perspective_balancer.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/perspective_balancer.py)

Measures evidence coverage balance across claims (not across text labels):

```python
class PerspectiveBalancer:
    def assess_balance(self, domain: str, claims: List[str]) -> BalanceReport:
        """For each claim, counts facts that support/contradict/are irrelevant.
        Flags claims with one-sided evidence.
        Generates targeted search recommendations for under-represented viewpoints."""
```

### Error Handling

- Graph too sparse for evaluation: report low readiness. Do not generate misleading scores.
- LLM scoring disagrees with expected rubric: log the discrepancy. Default to conservative score.

### Verification

```bash
python -m pytest tests/test_domain_readiness.py -v
# Test: Sparse graph -> readiness < 50%, with specific gap recommendations
# Test: Balanced sources -> balanced perspective report
```

---

## Phase 6: Advisory Mode -- On-Demand Claim Evaluation

> The system evaluates facts against claims at query time, never pre-judges.

### [NEW] [advisor.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/advisor.py)

The advisory engine -- the primary user-facing intelligence:

**`analyze_decision(description, domain)`**:

1. Extract claims from user's decision description
2. For each claim, retrieve relevant facts from graph
3. For each fact, ask LLM: "Does this fact make the claim more or less likely?" (see Appendix A for prompt)
4. Aggregate evidence -> produce structured advisory with confidence levels

**Output format**:

```
Decision: "Should I invest in DeFi yield farming?"

Claims evaluated:
1. "Yield farming is profitable"
   Supporting: [3 facts with citations]
   Contradicting: [2 facts with citations]
   Inferred: [1 chain inference]
   Verdict: CONTESTED -- evidence both ways

2. "Yield farming is safe"
   Contradicting: [4 facts with citations]
   Supporting: [1 fact]
   Unknown: No audit data for major protocols
   Verdict: LIKELY UNFAVORABLE -- strong contrary evidence

Knowledge gaps that affect this decision:
- No sources on insurance protocols (recommend searching)
- No historical data on similar protocol failures
```

**`generate_insights(domain)`**:

- Runs synthesis engine over entire domain graph
- Produces novel insights from chain reasoning
- Flags contradictions and patterns
- Each insight tagged with confidence tier

**`compare_perspectives(topic, domain)`**:

- Retrieves all facts related to topic
- Groups by claim -> evaluates evidence direction
- Produces balanced multi-perspective summary

### [NEW] [knowledge_exporter.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/knowledge_exporter.py)

Turns raw graph data into a human-readable knowledge report:

```python
class KnowledgeExporter:
    def export(self, domain: str, format: str = "markdown") -> str:
        """Produces a structured document from the knowledge graph.
        
        Sections:
        1. Domain overview (concept count, source count, readiness score)
        2. Key concepts with definitions and connected facts
        3. Inferred conclusions with reasoning chains
        4. Contradictions found between sources
        5. Knowledge gaps (what is missing)
        6. Source bibliography
        
        Each fact includes its citation. Each inference
        includes the chain and confidence level."""
    
    def export_to_file(self, domain: str, output_path: str, format: str = "markdown")
```

- Supported formats: Markdown (v1), HTML and PDF (v2)
- Calls `KnowledgeGraphProvider.export_graph()` for raw data
- Calls `SynthesisEngine` for inferences and contradictions
- Calls `DomainReadiness` for the overview section
- Output is a standalone document that is useful without ALP running

### [NEW] [api/routers/advisory_router.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/api/routers/advisory_router.py)

- `POST /api/advisory/analyze` -- analyze a decision
- `GET /api/advisory/insights/{domain}` -- generated insights
- `POST /api/advisory/compare` -- multi-perspective comparison
- `GET /api/advisory/readiness/{domain}` -- domain readiness report
- `GET /api/advisory/export/{domain}` -- export knowledge as document

### [MODIFY] [chat_engine.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/chat_engine.py)

- Add advisory mode to chat: responses include evidence tiers and citations
- Graph-enhanced context in prompts
- System prompt emphasizes evidence distinction:
  > "Always distinguish between what you know from sources (cite them), what you infer (explain the chain), and what you don't know (say so explicitly)."

### Error Handling

- Claim extraction from user query fails: ask user to rephrase the question more specifically.
- Too many facts per claim (>50): summarize top 10 most relevant. Note that full evidence was truncated.
- Contradicting LLM evaluations on same fact-claim pair across retries: flag as "evaluation uncertain" instead of picking one.

### Verification

```bash
python -m pytest tests/test_advisor.py -v
# Test: Same fact evaluates as "supporting" for one claim, "contradicting" for another
# Test: Advisory output has all three tiers represented
# Test: Unknown gaps are explicitly flagged
```

---

## Phase 7: User Interaction + Continuous Learning

> The system learns from the user and keeps learning from new sources.

### [NEW] [user_interaction_tracker.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/user_interaction_tracker.py)

Tracks what the user asks about to personalize gap analysis:

```python
class UserInteractionTracker:
    def record_query(self, query: str, domain: str, timestamp: datetime)
    def get_topic_frequency(self, domain: str) -> Dict[str, int]
    def get_priority_topics(self, domain: str, top_n: int) -> List[str]
```

- Stores queries in SQLite (not the graph -- this is user behavior, not domain knowledge)
- Aggregates topics from queries using keyword extraction
- Feeds into `DomainReadiness.assess()` to weight gaps by user interest

### [NEW] [correction_handler.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/correction_handler.py)

Handles user corrections to the knowledge graph:

```python
class CorrectionHandler:
    def mark_fact_incorrect(self, fact_id: str, reason: str, user_note: str)
    def remove_relationship(self, edge_id: str, reason: str)
    def confirm_inference(self, chain_id: str)
    def get_corrections_log(self, domain: str) -> List[Correction]
    def propagate_correction(self, fact_id: str) -> List[AffectedInference]
```

- Incorrect facts are soft-deleted (marked, not removed) so there is a history
- When a fact is marked incorrect, all inferences that depend on it are flagged for re-evaluation
- Confirmed inferences get a confidence boost
- Corrections are logged with timestamp and reason for audit trail

### [NEW] [api/routers/correction_router.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/api/routers/correction_router.py)

- `POST /api/corrections/mark-incorrect` -- mark a fact as wrong
- `POST /api/corrections/remove-relationship` -- remove a graph edge
- `POST /api/corrections/confirm` -- confirm an inference
- `GET /api/corrections/log` -- view correction history

### [NEW] [learning_scheduler.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/learning_scheduler.py)

- File watcher on `data/new_books/` -- new source detection
- Auto-queue new files for processing
- De-duplicate against already-processed sources
- Incremental graph update (add new nodes/edges, do not rebuild)
- Post-processing: run synthesis engine to detect new patterns/contradictions

### Knowledge Graph Temporal Features

Add to [knowledge_graph.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/knowledge_graph.py):

- Every node gets `learned_at` and `last_confirmed` timestamps
- Confidence decay: facts from old, unconfirmed sources lose confidence
- `get_stale_concepts(max_age_days)` -- concepts needing re-confirmation
- `get_evolution(concept)` -- how understanding of a concept changed over time

### [MODIFY] [source_manager.py](file:///c:/Users/Admin/OneDrive/Desktop/alp_project/src/learning/source_manager.py)

- Track source versions for incremental updates
- Detect when a new version of a previously-ingested source is added

### Error Handling

- Correction cascades break too many inferences: warn user "This correction affects N inferences. Proceed?" before applying.
- File watcher fails (permissions, disk): log, retry every 60 seconds. Show warning in UI.
- Duplicate source detected: show user which existing source it matches. Let user decide.

### Verification

```bash
python -m pytest tests/test_user_interaction_tracker.py -v
python -m pytest tests/test_correction_handler.py -v
python -m pytest tests/test_learning_scheduler.py -v
# Test: Ask 5 questions about topic X -> readiness report prioritizes X
# Test: Mark fact as wrong -> inferences depending on it are flagged
# Test: Drop new PDF -> auto-detected -> processed -> graph updated
```

---

## Phase 8: Integration, Demo + Polish

### End-to-End DeFi Domain Demo

1. Create goal: "Understand DeFi yield farming deeply"
2. System decomposes -> generates multi-perspective search recommendations
3. User drops 5-10 DeFi PDFs/papers into `data/new_books/`
4. System processes -> builds knowledge graph (50+ concepts, 200+ facts)
5. Domain readiness: system reports coverage, gaps, balance
6. Advisory: "What are the risks of yield farming?" -> structured 3-tier response
7. Synthesis: system produces novel insight from chain reasoning
8. Add new paper -> incremental update -> new insight detected
9. Correct a fact -> dependent inferences flagged
10. Export domain knowledge -> standalone Markdown report

### Frontend Integration

- Learning dashboard: goal progress, graph statistics, readiness meter
- Advisory panel with evidence tiers and citations
- Source management (drop files, view processing status)
- Correction interface (mark facts, confirm inferences)
- Processing report (which sources succeeded, which failed, why)
- Knowledge export button (download Markdown report)

### Knowledge Graph Visualization

**Library**: Cytoscape.js (open source, works offline, handles large graphs, has built-in layouts).

**API contract**:

- `GET /api/graph/{domain}/nodes` -- returns all concepts with metadata (name, type, fact count, edge count)
- `GET /api/graph/{domain}/edges` -- returns all relationships between concepts
- `GET /api/graph/{domain}/node/{id}` -- returns full detail: every fact, source, and inference for one concept

**Large graph handling**:

- Show only top 50 concepts by edge count by default. User can expand.
- Cluster related concepts into groups using community detection (Louvain algorithm from NetworkX).
- Zoom: overview shows clusters, zooming in reveals individual concepts.
- Search: type a concept name to center the view on it.

**Interactive features**:

- Click a concept node -> side panel shows all facts and sources for that concept.
- Click an edge -> shows the relationship type and the evidence behind it.
- Color coding: green = well-supported (3+ sources), yellow = single source, red = contested/contradicted, gray = uncertain.
- Gap indicators: dashed borders on concepts with low fact counts.

### Data Backup and Migration

**Automated backup**:

- On every ingestion completion, export the full knowledge graph to `data/backups/{domain}/{timestamp}.json`.
- Keep the last 5 backups per domain. Delete older ones.
- Backup includes: graph data, document trees, and vector store metadata (not embeddings -- those can be regenerated).

**Restore from backup**:

- `POST /api/admin/restore` -- restores a domain from a backup JSON file.
- Re-generates embeddings from stored text chunks (slow but lossless).

**Migration between graph providers**:

- Export from NetworkX: `data/knowledge_graph_{domain}.json` is already the portable format.
- Import to Neo4j: `KnowledgeGraphProvider.import_graph(data)` loads JSON into any provider.
- Migration path: install Docker, change config to Neo4j, run `python -m scripts.migrate_graph --domain defi` -> reads NetworkX JSON, writes to Neo4j.

### Integration Test Plan

Unit tests cover individual components. Integration tests cover the full pipeline:

```bash
python -m pytest tests/integration/ -v --timeout=600
```

| Test | What It Covers |
|---|---|
| `test_full_ingestion_pipeline.py` | Drop PDF -> extract text -> chunk -> embed -> extract facts -> build graph -> build tree -> verify all data stores have correct data |
| `test_query_pipeline.py` | Ingest document -> ask question -> verify answer cites correct source and page |
| `test_correction_pipeline.py` | Ingest -> extract fact -> mark fact wrong -> ask question -> verify corrected fact is excluded |
| `test_contradiction_detection.py` | Ingest 2 conflicting documents -> verify contradiction is flagged |
| `test_incremental_update.py` | Ingest doc A -> ingest doc B -> verify graph grows without losing doc A data |
| `test_export_pipeline.py` | Ingest -> build graph -> export -> verify export contains concepts, facts, inferences, gaps |
| `test_domain_isolation.py` | Create domain A, ingest -> switch to domain B, ingest -> verify no data leaks between domains |

Integration tests use small test documents (2-3 pages) to keep runtime under 10 minutes total.

---

## New Files Summary (20)

| File | Purpose |
|---|---|
| `src/chat/ollama_client.py` | Ollama HTTP integration |
| `src/learning/knowledge_graph.py` | Graph provider interface |
| `src/learning/graph_neo4j.py` | Neo4j graph backend |
| `src/learning/graph_networkx.py` | NetworkX graph fallback |
| `src/learning/fact_extractor.py` | Neutral fact extraction from text |
| `src/learning/agent_graph.py` | LangGraph learning cycle |
| `src/learning/synthesis_engine.py` | Chain reasoning + pattern detection |
| `src/retriever/vector_store.py` | Vector store provider interface |
| `src/retriever/document_tree_builder.py` | Hierarchical document tree builder for PageIndex |
| `src/retriever/graph_retriever.py` | Three-tier hybrid retrieval orchestrator |
| `src/learning/domain_readiness.py` | Domain mastery assessment |
| `src/learning/perspective_balancer.py` | Evidence balance analysis |
| `src/learning/knowledge_exporter.py` | Turns graph data into readable knowledge report |
| `src/advisor.py` | Advisory engine |
| `src/learning/learning_scheduler.py` | Continuous learning scheduler |
| `src/learning/user_interaction_tracker.py` | Tracks user question patterns |
| `src/learning/correction_handler.py` | Handles user corrections to graph |
| `api/routers/learning_router.py` | Learning API endpoints |
| `api/routers/advisory_router.py` | Advisory API endpoints |
| `api/routers/correction_router.py` | Correction API endpoints |

## Modified/Rewritten Files Summary (9)

| File | Changes |
|---|---|
| `src/chat/generator.py` | OllamaGenerator + factory pattern |
| `config.yaml` | Ollama, Nomic, Neo4j, domain settings |
| `src/chat_engine.py` | Ollama integration, advisory prompt mode |
| `src/learning/learning_processor.py` | Real extraction, graph + tree integration |
| `src/learning/goal_decomposer.py` | Ollama, multi-perspective recommendations |
| `src/chat/retriever.py` | Three-tier retrieval orchestrator |
| `src/retriever/hierarchical_retriever.py` | **REWRITE**: Replace vector filter with LLM tree reasoning |
| `src/learning/evaluator.py` | Ollama, graph-based evaluation |
| `src/learning/source_manager.py` | Incremental source tracking |

## New Dependencies

```
# requirements.txt additions
langgraph>=0.2.0         # Agent orchestration
langchain-core>=0.3.0    # LangGraph dependency
neo4j>=5.0               # Knowledge graph (optional if using NetworkX fallback)
networkx>=3.0            # Graph fallback + analytics
httpx>=0.27.0            # Async HTTP client for Ollama
watchdog>=4.0            # File system watcher for continuous learning
```

---

## Appendix A: Prompt Specifications

### Fact Extraction Prompt

```
System: You are a fact extraction engine. Extract only facts that are directly stated in the text. Do not add interpretation. Do not classify facts as positive or negative.

User: Extract facts from the following text. Return valid JSON.

Text: "{chunk_text}"
Source: "{source_name}", Page {page_number}

Return this exact JSON format:
{
  "concepts": ["list of key concepts mentioned"],
  "facts": [
    {"statement": "exact factual claim", "type": "fact|metric|definition", "value": "if metric, the number"}
  ],
  "relationships": [
    {"from": "concept A", "to": "concept B", "relation": "relates_to|depends_on|is_part_of|is_example_of|measured_by"}
  ]
}

Rules:
- Only extract what the text actually says. Do not infer.
- If the text is unclear, skip that part.
- Each fact must be a single, specific claim.
- Do not use the words "good", "bad", "positive", "negative", "pro", "con".
```

### Claim Evaluation Prompt

```
System: You are an evidence evaluator. Given a fact and a claim, determine whether the fact makes the claim more likely (supporting), less likely (contradicting), or has no effect (irrelevant). Explain your reasoning in one sentence.

User: 
Fact: "{fact_statement}" (Source: {source}, Page {page})
Claim: "{claim_text}"

Does this fact make the claim more likely, less likely, or is it irrelevant?

Return this exact JSON format:
{
  "verdict": "supporting|contradicting|irrelevant",
  "reasoning": "one sentence explanation",
  "confidence": "high|medium|low"
}
```

### Tree Navigation Prompt

```
System: You are a document navigator. Given a list of section summaries and a user question, pick the sections most likely to contain the answer. You are choosing where to look, not answering the question.

User:
Question: "{user_query}"

Document: "{document_title}"
Sections:
1. "{section_1_title}": {section_1_summary}
2. "{section_2_title}": {section_2_summary}
...

Which sections should I look in to answer this question? Return the section numbers as a JSON list: [1, 3, 5]
Only pick sections that are likely relevant. If none are relevant, return [].
```

---

## Appendix B: Realistic Performance Targets

Processing times depend heavily on hardware. Here are honest estimates:

### GPU Machine (RTX 3060 or better, 16GB RAM)

| Task | Estimated Time |
|---|---|
| Process a 50-page PDF (extract + chunk + embed + facts + tree) | 8-15 minutes |
| Answer a question (retrieve + reason + generate) | 15-45 seconds |
| Domain readiness assessment | 30-60 seconds |
| Advisory analysis (3 claims) | 1-3 minutes |

### CPU-Only Machine (8GB RAM, Phi3:mini)

| Task | Estimated Time |
|---|---|
| Process a 50-page PDF | 30-60 minutes |
| Answer a question | 1-3 minutes |
| Domain readiness assessment | 1-2 minutes |
| Advisory analysis (3 claims) | 5-10 minutes |

### How We Keep It Fast

- **Batch LLM calls**: Group multiple chunks into one prompt where possible. Extract facts from 3-5 chunks per call instead of one.
- **Cache tree summaries**: Once a document tree is built, it never needs rebuilding unless the source changes.
- **Lazy synthesis**: Run pattern detection and contradiction discovery as background tasks after ingestion, not during queries.
- **Progressive loading**: Show partial results as they arrive. Do not make the user wait for all three retrieval tiers to finish.

### Acceptable Wait Times (User-Facing)

- Ingestion: user drops a file, goes to do something else. Long waits are acceptable here.
- Questions: under 3 minutes on CPU. Under 45 seconds on GPU. These are the targets.
- Advisory: under 10 minutes on CPU. Under 3 minutes on GPU.

---

## Appendix C: Fact Extraction Quality Plan

The entire system depends on fact extraction being correct. This appendix defines how we test and maintain extraction quality.

### The Problem

An 8B parameter model will make mistakes when extracting structured facts from text. Expected error types:

1. **Hallucinated facts** -- the model adds facts not present in the text
2. **Missed facts** -- the model skips important facts
3. **Wrong relationships** -- the model connects concepts incorrectly
4. **Malformed output** -- the model does not return valid JSON

### The Benchmark

Create a validation set of 50 text chunks from real documents (diverse: financial, technical, legal). For each chunk, a human writes the correct extraction by hand. This is the ground truth.

Run the fact extractor on all 50 chunks. Compare against ground truth.

| Metric | Acceptable Threshold |
|---|---|
| Precision (facts extracted that are correct) | >= 85% |
| Recall (correct facts that were extracted) | >= 70% |
| Hallucination rate (facts not in the text) | <= 10% |
| JSON validity rate | >= 95% |

### How We Detect Bad Extractions at Runtime

1. **Schema validation**: Every LLM response is checked against the expected JSON schema. Invalid responses are retried once.
2. **Source verification**: For each extracted fact, check that key terms actually appear in the source text. Flag facts where the key concept is not found in the original chunk.
3. **Duplication check**: Before adding a fact to the graph, check if a semantically similar fact already exists from the same source. Duplicates are merged, not added twice.
4. **User review queue**: Facts with low source-verification scores are queued for user review. The user sees: "ALP extracted this fact from page 12. Does this look correct?"

### How We Improve Over Time

- Track which facts the user corrects (Phase 7). If a pattern emerges (e.g., the model consistently misinterprets legal clauses), update the extraction prompt.
- Re-run the benchmark after prompt changes to ensure quality does not regress.
