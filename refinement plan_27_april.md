# ALP Refinement Plan
**Date:** 27 April 2026  
**Version:** 1.0  
**Status:** Approved for Implementation  
**Priority:** Infrastructure First  
**Timeline:** Accelerated (3-6 months)

---

## The Soul of ALP (Mission Alignment)

> **ALP = "Your Private AI Research Assistant"**
> - Works 100% offline → **Privacy**
> - Source citations on every answer → **Verifiability**  
> - Shows PRO/CON/NEUTRAL views → **Multi-perspective**
> - Runs on your hardware → **Ownership**

**Every architectural decision must serve these 4 pillars.**

---

## Current State Analysis

| Aspect | Status | Risk |
|--------|--------|------|
| Code | 8,000+ lines, 110 files | God classes block evolution |
| Graph | 2,409 nodes, 7,109 edges, 67 communities | Single points of failure |
| Tests | 6 files, limited coverage | Fragile to changes |
| Dependencies | 15+ modules tightly coupled to KnowledgeGraphProvider | SPOF - 153 edges |
| Mission Alignment | Privacy, Verifiability, Multi-perspective, Ownership | Core is solid |

### Critical Breaking Points Identified

| Component | Risk Level | Edges | Why Critical |
|-----------|------------|-------|--------------|
| KnowledgeGraphProvider | 🔴 HIGH | 153 | Entire system depends on it |
| OllamaClient | 🔴 HIGH | 50+ | Hardcoded LLM dependency |
| ChromaDBManager | 🟡 MEDIUM | 30+ | Single vector store |
| CLARAFallbackManager | 🟡 MEDIUM | Scattered | Inconsistent usage |

---

## The Persona: Top 1% SWE (Anthropic)

### What They DO

| Action | Description |
|--------|-------------|
| **Analyze before Acting** | Study the graph, trace dependencies, understand the 153-edge impact before touching code |
| **Design Contracts First** | Create interfaces that allow swapping implementations without breaking consumers |
| **Make Hard Trade-offs** | Decide when to accept breaking changes vs. maintain backward compatibility |
| **Write Tests That Catch Bugs** | Tests that would have caught the last 3 bugs, not just coverage for its own sake |
| **Document The "Why"** | Every architectural decision gets a comment explaining the reasoning |
| **Model Consequences** | "If I change this, what breaks? What's the cascade?" |

### What They CHECK

**Before Writing Any Code:**
- Mission Alignment: Does this serve ALP's 4 pillars?
- Dependency Impact: Which modules import this? Will changes cascade?
- Interface Contracts: Am I breaking an ABC protocol?
- Test Coverage: What's the test strategy for this change?
- Edge Cases: What happens when this fails?

**During Implementation:**
- Type Safety: Are type hints complete? Will mypy pass?
- Naming Clarity: Will another developer understand this in 6 months?
- Error Handling: Is there a meaningful error message?
- Resource Cleanup: Are connections/handles properly closed?

**Before Confirming:**
- Backward Compatibility: Can existing code continue working?
- Migration Path: If breaking, is there a clear upgrade path?
- Documentation: Did I update docs/configs?
- Test Results: Do tests actually pass?

### Their GOAL

```
Build ALP into a system that:
1. STRENGTHENS Privacy-First → Every module works fully offline, no data leaves machine
2. ENSURES Verifiability → Every answer has source citations, confidence is statistical
3. DEEPENS Multi-Perspective → Robust conflict detection, nuanced PRO/CON/NEUTRAL
4. DELIVERS Ownership → User owns their data, AI, system - no vendor lock-in
```

---

## Execution Strategy

| Parameter | Value |
|-----------|-------|
| Priority | Infrastructure Safety (Phase 1) |
| Breaking Changes | Accepted where necessary |
| Timeline | Accelerated (3-6 months) |
| Backward Compatibility | Where possible, not always |

---

## Phase 1: Critical Infrastructure (Month 1)
**Goal**: Break single points of failure → Enable swapping implementations

### P0 - Must Do

| Action | Files Affected | Why |
|--------|----------------|-----|
| Create `src/interfaces/` with ABC protocols | All 15+ modules | Decouple from implementations |
| Abstract KnowledgeGraphProvider | learning/*, retriever/*, chat/* | Single SPOF (153 edges) |
| Abstract OllamaClient | chat/*, chat_engine.py | Enable LLM swap later |
| Abstract VectorStore | retriever/*, ingestion/* | Enable store swap |

### New Directory Structure
```
src/
├── interfaces/                    # NEW - Contracts
│   ├── __init__.py
│   ├── knowledge_graph.py         # ABCKnowledgeGraphProvider
│   ├── vector_store.py            # ABCVectorStore
│   ├── llm_client.py              # ABCLLMClient  
│   ├── retriever.py               # ABCRetriever
│   └── fallback.py                # ABCFallbackManager
```

### P1 - Should Do
- Add CLARAFallbackManager interface
- Abstract ChromaDBManager

---

## Phase 2: Split God Classes (Month 2-3)
**Goal**: Make code manageable → Easier to test, debug, extend

| File | Current | Split Into |
|------|---------|------------|
| analytics.py (781L) | Everything analytics | src/analytics/ (engine, health, tuner) |
| security.py (720L) | Auth, encryption, audit | src/security/ (auth, encryption, audit) |
| learning/cli.py (713L) | All CLI commands | src/cli/ (main, goals, sources, eval) |
| learning/models.py (640L) | All DB schemas | src/models/ (goals, resources) |
| migration_manager.py (780L) | Migration logic | src/migration/ (orchestrator, detector) |
| audit.py (755L) | Audit checks | src/audit/ (core, llm, conflict) |

**Rule**: Each new module has ONE responsibility

---

## Phase 3: Strengthen Multi-Perspective (Month 3-4)
**Goal**: Make the unique differentiator robust

| Area | Current | Improve To |
|------|---------|------------|
| Conflict Detection | Basic similarity | Graph-based conflict clusters |
| Confidence Scoring | Vector + LLM | Fully statistical |
| Perspective Extraction | Basic pro/con/neutral | Nuanced stances with evidence chains |
| Domain Learning | Manual approval | Automated with confidence thresholds |

---

## Phase 4: Privacy & Security Hardening (Month 4-5)
**Goal**: Strengthen core mission

| Area | Current | Target |
|------|---------|--------|
| Local-Only Mode | Config option | Enforced by default |
| Audit Trail | Basic logging | Immutable, searchable |
| Encryption | Fernet | AES-256 for backups |
| API Security | Rate limiting | Full TLS + API keys |

---

## Phase 5: Testing & Reliability (Month 5-6)
**Goal**: Make changes safe

| Area | Current | Target |
|------|---------|--------|
| Test Files | 6 | 30+ |
| Coverage | Partial | 80%+ core modules |
| Integration Tests | 1 | 10+ |
| E2E Flows | None | Doc → Answer |

---

## Quick Wins (Start Immediately)

| Action | Effort | Impact |
|--------|--------|--------|
| Add type hints to src/cli.py | 1 day | Better DX |
| Standardize docstring format | 2 days | Consistency |
| Add __init__.py exports | 1 day | Cleaner imports |
| Document existing interfaces | 2 days | Better understanding |

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Refactoring breaks existing code | Backward-compatible interfaces |
| Too much change at once | Phased rollout with testing |
| Lose momentum | Prioritize P0 items first |
| Test coverage gaps | Add tests before new features |

---

## Implementation Checklist

### Before Phase 1 Starts
- [x] Analyze current state (DONE)
- [x] Trace critical dependencies (DONE)
- [x] Identify breaking points (DONE)
- [x] Define persona responsibilities (DONE)
- [x] Get approval for plan (DONE)

### Phase 1 Complete When:
- [ ] src/interfaces/ created with all protocols
- [ ] KnowledgeGraphProvider has ABC implementation
- [ ] OllamaClient abstracted
- [ ] VectorStore abstracted
- [ ] All 15+ modules updated to use interfaces
- [ ] Tests pass for all interfaces

---

## Budget & Resources

| Resource | Estimate |
|----------|----------|
| Time (Phase 1) | 1 month |
| Time (Full Plan) | 3-6 months |
| New Files | ~20 (interfaces + splits) |
| Modified Files | ~50+ (migration) |
| Test Files | +24 (target: 30+) |

---

## Success Metrics

| Metric | Current | Target |
|--------|---------|--------|
| Single Points of Failure | 3 (critical) | 0 |
| Interface Coverage | 0% | 80%+ |
| Test Coverage | ~10% | 80%+ |
| God Classes | 8 (600+L files) | 0 |
| Mission Alignment | Solid | Strengthened |

---

**Plan Created By:** Top 1% SWE (Anthropic Persona)  
**Date:** 27 April 2026  
**Next Step:** Begin Phase 1 - Critical Infrastructure

---