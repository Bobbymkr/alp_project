# ALP Improvement Plan

This is a plan to make the ALP system better. The goal is to get a score of 95 out of 100.

---

## The Team

We have 4 people working on this:

1. **Tech Lead** - You. You check all the work and make big decisions.
2. **Backend Developer** - Works on the server code and the RAG system.
3. **ML Engineer** - Works on the smart parts like CLARA and perspectives.
4. **Frontend Developer** - Works on the website and testing.

---

## Time Needed

We need 20 weeks (5 months) to finish this.

---

## The Rules

- No money needed. All tools are free.
- Works without internet (offline).
- Only 10 people will use it at first.
- Must work on computers without special graphics cards (CPU only).
- Simple questions must answer in less than 2 seconds.
- Hard questions must answer in less than 10 seconds.
- First setup must take less than 5 minutes.

---

## The Languages We Use

- **Python** - This is the main language for the server.
- **Rust** - We might use this for parts that need to be very fast (optional).
- **TypeScript** - This is for the website.

---

## The Plan - 6 Parts

### Part 1: Planning and Setup (Weeks 1-3)

**What we do:**
- Talk about what needs to change.
- Set up computers for all 4 people.
- Make a list of all tasks.

**Week 1:**
- Day 1-2: Remove all secret codes that are written in the files.
- Day 3-5: Make the computer create new safe passwords automatically.

**Week 2:**
- Set up Git (tool to save code changes).
- Set up GitHub Actions (free tool to test code automatically).
- Create folders for the new code structure.

**Week 3:**
- Make the plan for Week 4 to Week 7.
- Check all the old code to find problems.
- Set up the test computer.

**Goal for this part:** 10% complete.

---

### Part 2: Core System Improvements (Weeks 4-7)

**What we do:**
- Split big files into small files.
- Make the code safer.
- Fix the RAG system.

**Week 4:**
- Split the big app.py file (3000 lines) into small files.
- Each new file must be less than 300 lines.
- Make folders: routers, middleware, core, services.

**Week 5:**
- Add input checking (make sure bad data cannot break the system).
- Add rate limiting (stop people from asking too many questions too fast).
- Fix file upload to stop hackers.

**Week 6:**
- Change chunking (how we cut documents into pieces).
- Use semantic chunking (cut by meaning, not by size).
- Test new chunking on 10 documents.

**Week 7:**
- Add hybrid search (use two ways to search: vector and text).
- Add reranking (put the best answers first).
- Test search speed.

**Goal for this part:** 30% complete.

---

### Part 3: Smart System Improvements (Weeks 8-12)

**What we do:**
- Make CLARA optional (users can turn it on or off).
- Fix multi-perspective system.
- Make everything faster.

**Week 8:**
- Make CLARA optional.
- Add a button in settings: "Use CLARA" yes or no.
- If yes: use compression. If no: skip it.

**Week 9:**
- Make multi-perspective work two ways:
  - Fast way: use cached perspectives (saved from before).
  - Slow way: calculate perspectives now (more accurate).
- Let users choose which way.

**Week 10:**
- Optimize CLARA for CPU computers.
- Use smaller models.
- Use quantization (make models use less memory).
- Test speed on CPU.

**Week 11:**
- Add parallel processing (do many things at the same time).
- Use ProcessPoolExecutor for Python.
- Test with 4 documents at the same time.

**Week 12:**
- Check speed: simple questions <2 seconds?
- Check speed: hard questions <10 seconds?
- Fix any slow parts.

**Goal for this part:** 50% complete.

---

### Part 4: Frontend Improvements (Weeks 13-15)

**What we do:**
- Make the website better.
- Add new features to the user interface.

**Week 13:**
- Update frontend to show CLARA on/off button.
- Update frontend to show perspective mode (fast or accurate).
- Test new buttons.

**Week 14:**
- Add progress bars for slow operations.
- Add better error messages.
- Make the setup process take less than 5 minutes.

**Week 15:**
- Add a dashboard to see system status.
- Add graphs for speed and memory use.
- Test everything.

**Goal for this part:** 65% complete.

---

### Part 5: Testing (Weeks 16-18)

**What we do:**
- Test everything with real systems.
- Make sure at least 85% of code is tested.
- Find and fix bugs.

**Week 16:**
- Write integration tests (test real systems together).
- Test the API with real requests.
- Test the database with real data.
- Use Docker Compose to run all services for testing.

**Week 17:**
- Write tests for CLARA (both on and off).
- Write tests for perspectives (both fast and slow modes).
- Write tests for security (try to break in).
- Run all tests in GitHub Actions (free).

**Week 18:**
- Check code coverage (must be 85% or more).
- Check all tests pass.
- Fix any failing tests.
- Document how to run tests.

**Goal for this part:** 80% complete.

---

### Part 6: Final Polish (Weeks 19-20)

**What we do:**
- Make documentation.
- Final checks.
- Release the new version.

**Week 19:**
- Write user guide (how to use ALP).
- Write developer guide (how to change code).
- Write API documentation.
- Use MkDocs (free tool for documentation).

**Week 20:**
- Final security check.
- Final speed check.
- Create release notes.
- Tag version 5.0.0.

**Goal for this part:** 100% complete.

---

## The Tools We Use (All Free)

### Programming Tools
- **Python 3.10+** - Main language
- **TypeScript** - Website language
- **Rust** - Optional fast language
- **Git** - Save code changes
- **GitHub** - Store code online

### Backend Tools
- **FastAPI** - Web server framework
- **ChromaDB** - Database for vectors
- **PostgreSQL** - Main database (optional)
- **Redis** - Fast memory storage (optional)
- **LlamaIndex** - RAG framework
- **rank-bm25** - Text search algorithm
- **sentence-transformers** - For reranking

### Testing Tools
- **pytest** - Run tests
- **pytest-cov** - Check test coverage
- **Docker Compose** - Run test systems
- **Playwright** - Test website automatically
- **Locust** - Test with many users
- **Bandit** - Check for security problems

### Quality Tools
- **ruff** - Check code style
- **black** - Format code automatically
- **mypy** - Check types
- **pre-commit** - Run checks before saving code

### Monitoring Tools
- **Prometheus** - Collect numbers about the system
- **Grafana** - Show pretty graphs
- **Loki** - Save logs

### Documentation Tools
- **MkDocs** - Make documentation website
- **OpenAPI** - Document API automatically

---

## Expected Scores

| Category | Current Score | Target Score | How We Improve |
|----------|---------------|--------------|----------------|
| Security | 35 | 90 | Remove hardcoded secrets, add input checking, add audit logs |
| Code Quality | 50 | 90 | Split big files, use types, use linters |
| Architecture | 50 | 85 | Modular design, clear structure |
| RAG System | 55 | 90 | Hybrid search, semantic chunking, reranking |
| Testing | 43 | 85 | 85% coverage, integration tests, CI/CD |
| Documentation | 58 | 85 | User guides, API docs, runbooks |
| User Experience | 46 | 80 | Simple setup, clear errors, <2s responses |
| Features | 56 | 85 | Optional CLARA, both perspective modes |
| **Total** | **58** | **95** | **Big improvement** |

---

## Week 1 Detailed Plan

### Day 1: Remove Hardcoded Secrets

**Tech Lead:**
- Find all files with hardcoded passwords or keys
- Make a list of all problems
- Create a plan to fix each one

**Backend Developer:**
- Open src/security.py
- Find line with password = "admin123"
- Remove this line
- Add code to generate random password

**ML Engineer:**
- Open config.yaml
- Find api_key: "alp-dev-key-2024"
- Remove this line
- Add code to create key on first run

**Frontend Developer:**
- Check frontend code for any hardcoded keys
- Remove any found
- Test that frontend still works

### Day 2: Create Safe Key System

**All developers:**
- Make new file: src/secure_keys.py
- Add class SecureKeyManager
- This class creates random keys
- Saves keys to file with safe permissions
- Reads keys when needed

Example code:
```python
import secrets
import os
from pathlib import Path

class SecureKeyManager:
    def __init__(self, data_folder):
        self.key_file = Path(data_folder) / ".api_key"
        
    def get_or_create_key(self):
        # Check if key already exists
        if self.key_file.exists():
            # Read existing key
            return self.key_file.read_text().strip()
        
        # Create new random key
        new_key = secrets.token_urlsafe(32)
        
        # Save to file
        self.key_file.write_text(new_key)
        
        # Set file permissions (owner only)
        os.chmod(self.key_file, 0o600)
        
        return new_key
```

### Day 3: Fix API Key System

**Backend Developer:**
- Open api/app.py
- Find where API key is checked
- Change to use SecureKeyManager
- Test with new key

**Tech Lead:**
- Review the changes
- Make sure old hardcoded key does not work anymore
- Check file permissions are correct

### Day 4: Fix Password System

**Backend Developer:**
- Open main.py
- Find first-time setup code
- Change to generate random password
- Show password to user on first run

**ML Engineer:**
- Test password generation
- Make sure password is strong
- Add check for password strength

### Day 5: Security Testing

**Frontend Developer:**
- Write test: old hardcoded key should fail
- Write test: new generated key should work
- Write test: file permissions are correct
- Run all tests

**Tech Lead:**
- Final review of all security changes
- Make sure no secrets in code
- Approve changes

---

## Important Code Examples

### 1. Making CLARA Optional

```python
# config.yaml
features:
  clara_enabled: false  # Users can change this

# src/chat.py
class ChatEngine:
    def __init__(self, config):
        self.clara_enabled = config.get("features", {}).get("clara_enabled", false)
        
    def retrieve_context(self, question):
        if self.clara_enabled and self._should_use_clara(question):
            return self._retrieve_with_clara(question)
        else:
            return self._retrieve_standard(question)
```

### 2. Multi-Perspective Two Modes

```python
# config.yaml
features:
  perspective_mode: "cached"  # or "realtime"

# src/perspective/extractor.py
class PerspectiveExtractor:
    def __init__(self, config):
        self.mode = config.get("features", {}).get("perspective_mode", "cached")
        self.cache = {}
        
    def extract(self, chunk):
        if self.mode == "cached":
            return self._extract_cached(chunk)
        else:
            return self._extract_realtime(chunk)
            
    def _extract_cached(self, chunk):
        # Use saved perspectives
        chunk_hash = hashlib.md5(chunk.encode()).hexdigest()
        if chunk_hash in self.cache:
            return self.cache[chunk_hash]
        # Calculate and save
        result = self._calculate_perspective(chunk)
        self.cache[chunk_hash] = result
        return result
        
    def _extract_realtime(self, chunk):
        # Calculate now (more accurate)
        return self._calculate_perspective(chunk)
```

### 3. Hybrid Search Implementation

```python
# src/retrieval/hybrid.py
from rank_bm25 import BM25Okapi
import numpy as np

class HybridRetriever:
    def __init__(self, chroma_collection):
        self.vector_store = chroma_collection
        self.bm25 = None
        self.documents = []
        
    def index(self, documents):
        # Build BM25 index
        tokenized = [doc.lower().split() for doc in documents]
        self.bm25 = BM25Okapi(tokenized)
        self.documents = documents
        
    def search(self, query, k=5):
        # Vector search
        vector_results = self.vector_store.query(
            query_texts=[query],
            n_results=k * 2
        )
        
        # BM25 search
        bm25_scores = self.bm25.get_scores(query.lower().split())
        top_bm25 = np.argsort(bm25_scores)[-k*2:]
        
        # Combine with RRF
        return self._rrf_fusion(vector_results, top_bm25, k)
        
    def _rrf_fusion(self, vector_results, bm25_results, k):
        # Reciprocal Rank Fusion
        scores = {}
        
        # Score vector results
        for rank, result in enumerate(vector_results):
            doc_id = result["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (rank + 1)
            
        # Score BM25 results
        for rank, doc_idx in enumerate(bm25_results):
            doc_id = self.documents[doc_idx]["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (rank + 1)
            
        # Return top k
        top_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]
        return [doc_id for doc_id, _ in top_docs]
```

### 4. Semantic Chunking

```python
# src/chunking/semantic.py
from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title

class SemanticChunker:
    def chunk_document(self, file_path):
        # Read document structure
        elements = partition_pdf(file_path)
        
        # Chunk by titles and sections
        chunks = chunk_by_title(
            elements,
            max_characters=1500,
            new_after_n_chars=1000,
            overlap=100
        )
        
        return [
            {
                "text": str(chunk),
                "metadata": {
                    "section": chunk.metadata.section,
                    "page": chunk.metadata.page_number
                }
            }
            for chunk in chunks
        ]
```

### 5. Integration Test Example

```python
# tests/integration/test_chat_api.py
import pytest
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)

def test_ask_question():
    # Test with real API
    response = client.post(
        "/chat",
        json={"question": "What is machine learning?"},
        headers={"X-API-Key": "test-key"}
    )
    
    assert response.status_code == 200
    assert "answer" in response.json()
    assert len(response.json()["answer"]) > 0
    
def test_clara_on_and_off():
    # Test with CLARA enabled
    response_on = client.post(
        "/chat",
        json={"question": "Analyze this document", "use_clara": True}
    )
    assert response_on.status_code == 200
    
    # Test with CLARA disabled
    response_off = client.post(
        "/chat",
        json={"question": "Analyze this document", "use_clara": False}
    )
    assert response_off.status_code == 200
    
def test_perspective_modes():
    # Test cached mode
    response_cached = client.post(
        "/chat/perspectives",
        json={"question": "Compare views", "mode": "cached"}
    )
    assert response_cached.status_code == 200
    
    # Test realtime mode
    response_realtime = client.post(
        "/chat/perspectives",
        json={"question": "Compare views", "mode": "realtime"}
    )
    assert response_realtime.status_code == 200
```

---

## Questions and Answers

**Q: What if something breaks?**
A: We use Git to save all changes. If something breaks, we can go back to the old version.

**Q: How do we know if we are on track?**
A: We check the scores every 2 weeks. If a score is low, we focus on that area.

**Q: What if we find more problems?**
A: We add them to the plan. The plan can change if needed.

**Q: Do we work every day?**
A: Yes, 5 days per week. Weekends are for rest.

**Q: What happens after week 20?**
A: We maintain the system and add small improvements. We listen to the 10 users and fix their problems.

---

## Success Checklist

At the end of 20 weeks, we should have:

- [ ] No hardcoded secrets in code
- [ ] All files are less than 300 lines
- [ ] Simple questions answer in <2 seconds
- [ ] Hard questions answer in <10 seconds
- [ ] Setup takes <5 minutes
- [ ] CLARA can be turned on or off
- [ ] Multi-perspective has two modes
- [ ] 85% or more code is tested
- [ ] All tests pass
- [ ] Documentation is complete
- [ ] Score is 95 or higher

---

This plan will take ALP from 58/100 to 95/100 in 20 weeks.

Approved by: _________________

Date: _________________
