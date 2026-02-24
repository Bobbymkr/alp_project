# ALP: What We Expect at the End

**Document type**: Project expectations
**Written for**: Everyone on the team
**Rule**: If the system cannot do what is listed here, the project is not done.

---

## What ALP Is

ALP is a system that learns about a topic and becomes an expert in that topic.

It reads documents. It finds facts. It connects facts together. It finds things that no single document says on its own. It tells you what it knows, what it thinks, and what it does not know. It always tells you where each piece of information came from.

ALP does not use the internet. Everything runs on your computer. No data leaves your machine. Ever.

---

## What ALP Must Do When It Is Done

### 1. Learn From Documents

- The user drops PDF files, text files, or audio files into a folder.
- ALP reads them. It pulls out facts. It stores them in a knowledge graph.
- Facts are stored as facts. ALP does not label them as good or bad at this stage.
- ALP remembers which document and which page each fact came from.

### 2. Understand a Topic Deeply

- ALP does not just store words. It builds a map of ideas.
- The map shows how ideas connect to each other.
- Example: "yield farming" connects to "liquidity pools" which connects to "smart contracts."
- ALP can follow these connections to reach ideas that are far apart.
- ALP preserves document structure. It knows that Section 4.2 is part of Chapter 4. It does not break documents into disconnected pieces.
- ALP uses three ways to find information: structure-based search for precise sections, meaning-based search for general concepts, and graph-based search for connections between ideas. It picks the best method for each question.

### 3. Create New Knowledge

- ALP can combine facts from different documents to make new statements.
- These new statements exist in no single document. ALP made them by following the connections in its map.
- Example: Document A says "X needs Y". Document B says "Y fails under Z". ALP says: "X is at risk under Z." No document said this directly.
- ALP clearly marks these statements as "inferred" and shows the chain of reasoning.

### 4. Know What It Does Not Know

- ALP tracks what topics it searched for but found nothing about.
- When asked a question, if ALP has no facts about it, ALP says: "I do not have information about this."
- ALP does not make things up. It does not guess without telling you it is guessing.
- If ALP reasons by connecting ideas, it tells you the chain is long and the confidence is low.

### 5. Answer Questions With Evidence

Every answer ALP gives must have three clear parts:

- **What it knows from sources.** These are facts from documents. It cites the document, the page, and the exact statement.
- **What it infers.** These are conclusions from connecting facts. It shows the chain: "Fact A leads to Fact B leads to this conclusion."
- **What it does not know.** These are gaps. It says what is missing and suggests what the user should look for.

### 6. Give Advice on Decisions

- The user describes a decision. Example: "Should I invest in yield farming?"
- ALP breaks the decision into claims. Example: "Yield farming is profitable" and "Yield farming is safe."
- For each claim, ALP finds facts that support it and facts that go against it.
- The same fact can support one claim and go against another. ALP handles this correctly.
- ALP gives a structured answer: what the evidence says for, what it says against, and what is unknown.

### 7. Stay Balanced

- ALP does not take sides. It presents evidence from all directions.
- ALP measures how balanced its knowledge is. If it has many facts supporting a claim but few facts against it, it tells the user: "Your knowledge on this topic is one-sided."
- ALP suggests what to search for to fill the gap.

### 8. Keep Learning

- When the user drops a new document into the folder, ALP picks it up automatically.
- It adds the new facts to the existing knowledge graph. It does not rebuild everything.
- After adding new information, ALP checks if the new facts change any previous conclusions.
- If a new fact contradicts an old fact, ALP flags the contradiction.

### 9. Run Fully Offline

- No internet connection is needed at any point after initial setup.
- The language model runs locally through Ollama.
- The knowledge graph runs locally through Neo4j or NetworkX.
- The vector database runs locally through ChromaDB.
- All data stays on the user's machine.

### 10. Work on Any Laptop

- ALP must work on laptops without a GPU.
- On a laptop with 8 GB of RAM, it must work. It may be slower, but it must work.
- ALP picks the right model size based on available memory.

### 11. Learn From the User's Questions

- ALP notices what the user asks about most often.
- If the user asks many questions about "smart contract security" but none about "governance," ALP adjusts.
- The readiness report and gap analysis prioritize areas the user cares about.
- ALP does not just learn the domain. It learns what matters to this specific user.

### 12. Accept Corrections From the User

- The user can tell ALP: "This fact is wrong."
- The user can tell ALP: "These two concepts are not related."
- The user can confirm an inference: "Yes, this conclusion is correct."
- ALP updates the knowledge graph based on these corrections.
- Corrected facts are marked so ALP does not repeat the mistake.
- When a fact is corrected, all conclusions that depended on that fact are flagged for review.

### 13. Export Knowledge

- ALP can export everything it has learned about a domain as a structured Markdown document.
- The export includes: a domain overview, all concepts with definitions, key facts with citations, inferred conclusions with reasoning chains, contradictions found, and gaps that remain.
- The export includes a source bibliography at the end.
- This document is useful on its own, even without ALP running.

### 14. Know When Facts Are Old

- Every fact has a date: when ALP learned it and when the source was published.
- If a fact is old and no newer source has confirmed it, ALP says so.
- Example: "This information is from 2024. No newer source has confirmed or updated it."
- Old facts are not deleted. They are marked as potentially outdated.

### 15. Show the Knowledge Map

- ALP shows a visual map of its knowledge. The user can see concepts as nodes and connections as lines between them.
- Clicking a concept shows the facts and sources behind it.
- Clicking a connection shows the relationship type and evidence.
- Gaps are visible: areas with few connections or missing information stand out.
- Color coding shows confidence: well-supported concepts look different from single-source or contested concepts.
- Large graphs are handled by showing the most important concepts first and letting the user expand.
- This builds trust. The user can see what ALP knows and how it is structured.

### 16. Meet Performance Targets

On a machine with a GPU (RTX 3060 or better):

- Processing a 50-page PDF takes less than 15 minutes.
- Answering a question takes less than 45 seconds.
- Analyzing a decision takes less than 3 minutes.

On a CPU-only laptop (8 GB RAM):

- Processing a 50-page PDF takes less than 60 minutes.
- Answering a question takes less than 3 minutes.
- Analyzing a decision takes less than 10 minutes.

These are maximum acceptable times. Faster is better. Processing documents is a background task -- the user does not need to wait.

### 17. Handle Errors Without Crashing

- If a document is corrupted or unreadable, ALP skips it and tells the user which file failed and why.
- If the language model gives a bad response, ALP retries once. If it still fails, ALP reports the error instead of using the bad response.
- If a component fails (Neo4j goes down, disk is full), ALP tells the user what happened and what to do. ALP does not crash silently.
- ALP never uses bad data. It prefers to report "I could not process this" over using a wrong extraction.

---

## What the User Experience Looks Like

### Setting a Learning Goal

The user says: "I want to learn about DeFi yield farming."

ALP responds with:

- A list of sub-topics to learn about.
- A list of search suggestions, split into three groups:
  - Searches to find supporting evidence.
  - Searches to find criticism and risks.
  - Searches to find basic definitions and fundamentals.

ALP does not search the internet itself. The user searches and downloads. Privacy is protected.

### Checking Progress

The user asks: "How much do I know about this topic?"

ALP responds with:

- A readiness score from 0 to 100.
- A list of concepts it knows well.
- A list of gaps: concepts it has not learned about or has weak information on.
- A balance report: how one-sided the evidence is for key claims.

### Asking for Advice

The user asks: "What are the risks of yield farming?"

ALP responds with a structured answer. Each statement is marked:

- "Based on source X, page Y" for direct evidence.
- "Inferred from the connection between A and B" for reasoned conclusions.
- "I do not have information about this" for gaps.

The answer includes risks that ALP found directly in sources, risks that ALP inferred by connecting facts, and areas where ALP cannot assess the risk because information is missing.

---

## Technical Requirements

### Every Part Must Be Swappable

- If a better language model comes out, we change one config file. Nothing else changes.
- If a better vector database comes out, we write one adapter class. Nothing else changes.
- If a better graph database comes out, we write one adapter class. Nothing else changes.
- The system is built so each part can be replaced without affecting the rest.

### Every Fact Must Be Traceable

- Every fact in the system links back to its source document, page number, and extraction date.
- Every inference links back to the chain of facts that produced it.
- Every uncertainty links back to the queries that returned no results.
- Every user correction links back to the original fact and the reason for correction.

### The System Must Be Honest

- ALP never presents an inference as a fact.
- ALP never hides uncertainty.
- ALP never gives a confident answer when the evidence is weak or missing.
- If evidence is one-sided, ALP says so.

### Domains Must Be Isolated

- Each domain has its own knowledge graph, vector store, and document trees.
- The user works with one domain at a time. Switching domains is explicit.
- Knowledge from one domain does not leak into another.

### Fact Extraction Must Be Reliable

- At least 85% of extracted facts must be correct (present in the source text).
- No more than 10% of extractions should be hallucinated (not in the source text).
- Every extraction output must be valid structured data. Invalid outputs are caught and retried.
- Facts with low confidence are queued for user review.

### Data Must Be Safe

- ALP automatically backs up the knowledge graph after every ingestion.
- If data is corrupted, ALP can restore from a backup.
- If the user switches from NetworkX to Neo4j, they can migrate without re-ingesting all documents.

---

## How We Know the Project Is Done

| Test | Pass Condition |
|---|---|
| Drop 10 PDF documents about DeFi into the folder | ALP processes all of them without errors |
| Ask ALP how many concepts it learned | ALP reports at least 50 concepts with connections |
| Ask "What is yield farming?" | ALP answers with citations to specific documents and pages |
| Ask "What are the risks of yield farming?" | ALP gives evidence-based risks, inferred risks, and lists what it does not know |
| Drop a document that contradicts an earlier one | ALP detects the contradiction and flags it |
| Ask about a topic with no sources | ALP says "I do not have information about this" instead of guessing |
| Ask a question where the same fact supports one claim and contradicts another | ALP handles this correctly and explains both sides |
| Check the readiness report | It shows coverage, gaps, and balance for the domain |
| Run on a laptop with no GPU and 8 GB RAM | ALP works. It is slower but it works. |
| Disconnect from the internet and use all features | Everything works offline |
| Ask five questions about the same sub-topic, then check the readiness report | The report prioritizes that sub-topic in its gap analysis |
| Tell ALP "This fact is wrong" and ask a question that used that fact | ALP no longer uses the corrected fact in its answer |
| Export the domain knowledge | ALP produces a structured document with concepts, facts, citations, inferences, and gaps |
| Ingest a document from 2023 and a document from 2026 on the same topic | ALP marks the 2023 facts as potentially outdated when the 2026 source covers the same area |
| Open the knowledge map | The user sees concepts, connections, and gaps visually |
| Process a 50-page PDF on a CPU-only laptop | Processing completes in less than 60 minutes |
| Drop a corrupted PDF into the folder | ALP skips it, reports the error, and continues processing other files |
| Export the domain knowledge and open the file | The export is a readable document with concepts, facts, citations, inferences, contradictions, and gaps |
| Ingest documents into domain A, then switch to domain B and ingest different documents | Domain A data does not appear in domain B queries |
| Run the full pipeline integration test | PDF drop to verified answer completes without manual steps |

If all 20 tests pass, the project meets expectations.

---

## What This Project Does Not Do

- ALP does not browse the internet.
- ALP does not make decisions for the user. It gives information and analysis. The user decides.
- ALP does not work across multiple domains at the same time in this version. One domain first, done well.
- ALP does not fine-tune or retrain the language model. The model stays the same. The knowledge is in the graph, not in the model weights.

---

## One Line Summary

ALP reads your documents, builds a map of knowledge, creates insights no single document contains, learns what matters to you, lets you correct it, and tells you exactly what it knows, what it thinks, and what it does not know.
