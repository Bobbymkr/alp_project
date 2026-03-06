# ALP Multi-Perspective Intelligence System

**Status:** Phase 3 Complete (Core Engine + Integration + Frontend)  
**Version:** 1.2.0  
**Last Updated:** 2026-02-16  
**Timeline:** 4-5 weeks total (Phase 1-3 of 4 complete)

---

## Executive Summary

The Multi-Perspective Intelligence System transforms ALP from a passive RAG system into an Active Knowledge Partner that:
- Learns domains on-demand with user approval
- Automatically extracts multiple perspectives (pro/con/viewpoints)
- Preserves intentional conflicts rather than smoothing them over
- Presents balanced decision support with statistical confidence scores
- Supports both CLI and web interfaces

### Key Differentiators

| Feature | Before | After |
|---------|--------|-------|
| Knowledge | Passive storage | Active domain learning |
| Perspective | Single view | Multi-perspective with conflicts |
| Confidence | Similarity only | Statistical composite |
| Decisions | Raw Q&A | Structured pros/cons + synthesis |

---

## Implementation Status

### Phase 1: Core Engine ✅ COMPLETE

| Component | Status | File | Lines |
|-----------|--------|------|-------|
| Data Models | ✅ Complete | `src/perspective/models.py` | 520 |
| LLM Prompts | ✅ Complete | `src/perspective/prompts.py` | 175 |
| Perspective Extractor | ✅ Complete | `src/perspective/extractor.py` | 410 |
| Confidence Calculator | ✅ Complete | `src/perspective/confidence.py` | 270 |
| Conflict Detector | ✅ Complete | `src/perspective/conflict.py` | 430 |
| Domain Registry | ✅ Complete | `src/perspective/domain.py` | 380 |
| Pipeline Integration | ✅ Complete | `src/perspective/integration.py` | 220 |
| Unit Tests | ✅ Complete | `tests/unit/test_perspective.py` | 470 |
| Configuration | ✅ Complete | `config.yaml` (added section) | 45 |

**Total New Code:** ~3,400 lines  
**Test Coverage:** 33 tests passing

### Phase 2: Integration ✅ COMPLETE

| Component | Status | File | Lines |
|-----------|--------|------|-------|
| ChatEngine Extension | ✅ Complete | `src/chat.py` | +250 |
| API Endpoints | ✅ Complete | `api/app.py` | +350 |
| CLI Commands | ✅ Complete | `src/cli.py` | +200 |
| Business Logic | ✅ Complete | `src/business_logic.py` | +250 |
| Main Menu Integration | ✅ Complete | `main.py` | +10 |

**Phase 2 Total:** ~1,060 new lines  
**Endpoints Added:** 
- `POST /chat/perspectives` - Multi-perspective chat
- `GET /domains` - List all domains
- `POST /domains/request` - Request new domain
- `GET /domains/{id}/status` - Domain status
- `POST /domains/{id}/sources` - Add source
- `POST /domains/{id}/approve/{source_id}` - Approve source
- `GET /conflicts` - List conflicts
- `GET /conflicts/{id}` - Conflict details

**CLI Options Added:**
- 9. Multi-Perspective Chat
- 10. Domain Management
- 11. View Conflicts

### Phase 3: Frontend ✅ COMPLETE

| Component | Status | File | Lines |
|-----------|--------|------|-------|
| Confidence Bars | ✅ Complete | `frontend-v2/src/components/alp-confidence-bar.ts` | 210 |
| Conflict Cards | ✅ Complete | `frontend-v2/src/components/alp-conflict-card.ts` | 320 |
| Perspectives Panel | ✅ Complete | `frontend-v2/src/components/alp-perspectives-panel.ts` | 500 |
| Domain Manager UI | ✅ Complete | `frontend-v2/src/components/alp-domain-manager.ts` | 650 |
| API Client Extension | ✅ Complete | `frontend-v2/src/core/api/client.ts` | +50 |

**Phase 3 Total:** ~1,730 new lines

**Frontend Exports:**
- `AlpConfidenceBar` - Visual confidence indicator (0-100%)
- `AlpConflictCard` - Pro vs Con conflict display
- `AlpPerspectivesPanel` - Sidebar with perspective filtering
- `AlpDomainManager` - Domain list, detail, source approval

### Phase 4: Testing & Polish ⏳ IN PROGRESS

| Component | Status | Description |
|-----------|--------|-------------|
| Integration Tests | ⏳ Pending | End-to-end perspective flow |
| E2E Tests | ⏳ Pending | Domain learning workflow |
| Documentation | ⏳ Pending | API docs, user guide |

---

## Architecture

### High-Level Design

```
┌─────────────────────────────────────────────────────────────┐
│                     ALP Multi-Perspective System            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Web UI     │  │    CLI       │  │   API Layer  │     │
│  │  (React)     │  │  (Rich Text) │  │   (FastAPI)  │     │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘     │
│         └───────────────────┼───────────────────┘          │
│                             ▼                              │
│                  ┌──────────────────┐                     │
│                  │  Chat Orchestrator │                    │
│                  │  (Session Mgmt)   │                    │
│                  └────────┬─────────┘                     │
│                           ▼                                │
│  ┌─────────────────────────────────────────────────────┐  │
│  │           Multi-Perspective Engine                   │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │  │
│  │  │ Perspective │  │   Conflict  │  │ Confidence  │  │  │
│  │  │  Extractor  │  │  Detector   │  │  Calculator │  │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  │  │
│  └─────────────────────────────────────────────────────┘  │
│                           ▼                                │
│  ┌─────────────────────────────────────────────────────┐  │
│  │           Active Learning Module                     │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │  │
│  │  │   Domain    │  │   Source    │  │   Learning  │  │  │
│  │  │   Registry  │  │   Fetcher   │  │   Pipeline  │  │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  │  │
│  └─────────────────────────────────────────────────────┘  │
│                           ▼                                │
│  ┌─────────────────────────────────────────────────────┐  │
│  │              Enhanced Data Layer                     │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │  │
│  │  │  ChromaDB   │  │  Conflict   │  │   Domain    │  │  │
│  │  │  (Vectors)  │  │   Graph     │  │   Registry  │  │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Data Models

#### PerspectiveMetadata

Lightweight metadata stored in ChromaDB:

```python
@dataclass
class PerspectiveMetadata:
    perspective_type: Literal["pro", "con", "neutral", "viewpoint_a", "viewpoint_b"]
    stance: Literal["supportive", "critical", "skeptical", "neutral"]
    confidence_extraction: float  # 0.0-1.0
    domain_tags: List[str]
    topics: List[str]
    chunk_id: str
    source_type: str
    conflicts_with: List[str]
    supports: List[str]
```

#### SourceAuthority Scoring

Purely statistical - no LLM judgment:

```python
# Base scores
arxiv: 0.90
youtube_verified: 0.75
youtube_general: 0.60
pdf_academic: 0.80
pdf_general: 0.70
web: 0.50

# Multipliers
arxiv_highly_cited: 1.05
youtube_verified_educational: 1.3
pdf_academic_publisher: 1.3
```

#### Confidence Formula

```
confidence = (
    vector_similarity * 0.25 +
    source_authority * 0.30 +
    extraction_quality * 0.25 +
    perspective_clarity * 0.20
)
```

---

## File Structure

### New Files Created

```
alp_project/
├── src/
│   └── perspective/
│       ├── __init__.py           # Module exports
│       ├── models.py             # Data models (520 lines)
│       ├── prompts.py            # LLM prompts (175 lines)
│       ├── extractor.py          # Perspective extraction (410 lines)
│       ├── confidence.py         # Confidence calculator (270 lines)
│       ├── conflict.py           # Conflict detection (430 lines)
│       ├── domain.py             # Domain registry (380 lines)
│       └── integration.py        # Pipeline integration (220 lines)
├── data/
│   ├── domains/                  # YAML domain configs
│   └── perspective_cache/        # Extraction cache
└── tests/
    └── unit/
        └── test_perspective.py   # Unit tests (470 lines)
```

### Frontend Files Created

```
alp_project/frontend-v2/src/
├── core/
│   └── types/
│       └── perspective.ts        # TypeScript interfaces (200 lines)
├── components/
│   ├── alp-confidence-bar.ts     # Confidence indicator (210 lines)
│   ├── alp-conflict-card.ts      # Conflict display (320 lines)
│   ├── alp-perspectives-panel.ts # Sidebar panel (500 lines)
│   └── alp-domain-manager.ts     # Domain management (650 lines)
└── core/
    └── api/
        └── client.ts             # Extended with perspective APIs (+50 lines)
```

### Modified Files

```
alp_project/
├── config.yaml                   # Added perspectives config
├── src/
│   └── ingestion/
│       └── pipeline.py           # Added perspective extraction hook
└── frontend-v2/
    └── src/
        └── main.ts              # Added component exports
```

---

## Configuration

### config.yaml Section Added

```yaml
# Multi-Perspective Intelligence System Configuration
perspectives:
  enabled: true
  extraction_batch_size: 10
  confidence_threshold: 0.6
  max_retries: 3
  retry_delay_seconds: 2
  cache_enabled: true
  
  # Confidence calculation weights (must sum to 1.0)
  confidence:
    weight_vector_similarity: 0.25
    weight_source_authority: 0.30
    weight_extraction_quality: 0.25
    weight_perspective_clarity: 0.20
  
  # Source authority scoring rubric
  source_authority:
    arxiv: 0.90
    youtube_verified: 0.75
    youtube_general: 0.60
    pdf_academic: 0.80
    pdf_general: 0.70
    web: 0.50
    audio: 0.55
    video: 0.55
    code: 0.65
  
  # Conflict detection settings
  conflict_detection:
    similarity_threshold: 0.85
    min_confidence: 0.7
    min_chunks_per_cluster: 2
    max_clusters_per_domain: 100
    cache_enabled: true
  
  # Domain learning settings
  domains:
    domains_dir: data/domains
    auto_fetch_enabled: true
    approval_required: true
    youtube_channels: []
```

### Feature Flag

```yaml
features:
  perspectives_enabled: true
```

---

## Usage Examples

### Perspective Extraction

```python
from src.perspective import PerspectiveExtractor, ConfidenceCalculator

# Initialize with existing ChatEngine
extractor = PerspectiveExtractor(chat_engine, config, logger)

# Extract perspectives from chunks
results = await extractor.extract_batch(chunks, domain_context="finance")

# Each result contains:
# - perspective_type: "pro" | "con" | "neutral" | "viewpoint_a" | "viewpoint_b"
# - stance: "supportive" | "critical" | "skeptical" | "neutral"
# - confidence: 0.0-1.0
# - topics: List[str]
# - key_claims: List[str]
```

### Confidence Calculation

```python
from src.perspective import ConfidenceCalculator

calculator = ConfidenceCalculator(config)

# Calculate confidence score
confidence = calculator.calculate(
    vector_similarity=0.85,
    source_type="arxiv",
    extraction_quality=0.90,
    perspective_clarity=0.80,
)
# Result: 0.86

# Get detailed breakdown
breakdown = calculator.calculate_breakdown(
    vector_similarity=0.85,
    source_type="arxiv",
    extraction_quality=0.90,
    perspective_clarity=0.80,
)
print(breakdown.to_dict())
```

### Domain Management

```python
from src.perspective import DomainRegistry, DomainSource

registry = DomainRegistry(config, logger)

# Create a new domain
domain = registry.create_domain(
    "finance",
    "Finance & Investing",
    "Personal finance and investment strategies"
)

# Add sources for approval
source = DomainSource(
    source_id="src_001",
    source_type="arxiv",
    url_or_path="https://arxiv.org/abs/2301.12345",
    title="Modern Portfolio Theory",
)
registry.add_source("finance", source)

# Approve source
registry.approve_source("finance", "src_001", "user_001")

# Get domain status
status = registry.get_domain_status("finance")
```

### Conflict Detection

```python
from src.perspective import ConflictDetector

detector = ConflictDetector(embedder, chat_engine, config, logger)

# Detect conflicts in chunks
conflicts = await detector.detect_conflicts(chunks, domain="finance")

# Each conflict contains:
# - cluster_id: Unique identifier
# - topic: The debated topic
# - pro_chunks: Chunk IDs supporting
# - con_chunks: Chunk IDs opposing
# - pro_strength: Aggregate confidence
# - con_strength: Aggregate confidence
# - consensus_score: 0-1 (0 = conflict, 1 = agreement)
```

---

## Frontend Usage Examples

### Confidence Bar Component

```typescript
import { AlpConfidenceBar } from './components/alp-confidence-bar';

// Display confidence indicator
const bar = document.createElement('alp-confidence-bar') as AlpConfidenceBar;
bar.confidence = 0.86;
bar.size = 'md';
bar.showLabel = true;
bar.showBreakdown = true;
document.body.appendChild(bar);
```

### Perspectives Panel

```typescript
import { AlpPerspectivesPanel, getAPIClient } from './main';

// Multi-perspective chat
const client = getAPIClient();
const response = await client.sendPerspectiveChat(
  "What are the pros and cons of index funds?",
  "finance"
);

// Display panel
const panel = document.createElement('alp-perspectives-panel') as AlpPerspectivesPanel;
panel.data = response;
panel.activeFilter = 'all';
document.body.appendChild(panel);

// Listen for filter changes
panel.addEventListener('filter-change', (e: CustomEvent) => {
  console.log('Filter changed:', e.detail.filter);
});
```

### Conflict Card

```typescript
import { AlpConflictCard } from './components/alp-conflict-card';

const card = document.createElement('alp-conflict-card') as AlpConflictCard;
card.conflict = {
  topic: "Index fund flexibility",
  consensus_score: 0.35,
  pro_chunks: ["chunk_1", "chunk_2"],
  con_chunks: ["chunk_3"],
  pro_strength: 0.82,
  con_strength: 0.75,
};
card.expanded = false;
document.body.appendChild(card);

// Listen for toggle
card.addEventListener('toggle', (e: CustomEvent) => {
  console.log('Expanded:', e.detail.expanded);
});
```

### Domain Manager

```typescript
import { AlpDomainManager } from './components/alp-domain-manager';

const manager = document.createElement('alp-domain-manager') as AlpDomainManager;
document.body.appendChild(manager);

// Domain manager provides:
// - List view of all domains
// - Detail view with statistics
// - Source approval workflow
// - New domain request form
```

---

## Testing

### Run Unit Tests

```bash
cd alp_project
python -m pytest tests/unit/test_perspective.py -v
```

### Test Results

```
33 passed in 0.21s
```

### Test Coverage

| Module | Tests | Status |
|--------|-------|--------|
| PerspectiveMetadata | 4 | ✅ |
| SourceAuthority | 6 | ✅ |
| ConflictCluster | 4 | ✅ |
| DomainConfig | 3 | ✅ |
| ExtractionResult | 2 | ✅ |
| MultiPerspectiveResponse | 3 | ✅ |
| ConfidenceWeights | 4 | ✅ |
| ConfidenceCalculator | 6 | ✅ |

---

## Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| Metadata-based storage | Reuse existing ChromaDB, no schema changes |
| Reuse existing LLM | Leverage ChatEngine infrastructure, no new dependencies |
| YAML domain configs | Human-readable, version controllable |
| Async batch processing | Efficient LLM usage, handles 100s of chunks |
| Background migration | Non-blocking update of existing data |
| Multi-view UI | Perspectives in chat + dedicated debates view + sidebar |

---

## Dependencies

All dependencies already exist in the project:

- `chromadb` - Vector storage
- `langchain` - Document handling
- `transformers` - LLM inference
- `sentence-transformers` - Embeddings
- `pyyaml` - Domain config files
- `pydantic` - Data validation

---

## Migration Strategy

For existing ChromaDB data:

1. **Background Migration** - Process chunks incrementally
2. **Progress Tracking** - `logs/perspective_migration.json`
3. **Resume on Restart** - Continue if interrupted
4. **Default State** - Existing chunks marked as `unclassified`

---

## Performance Considerations

- **Batch Processing:** 10 chunks per LLM call (configurable)
- **Caching:** Extraction results cached by text hash
- **Lazy Loading:** LLM loaded only when needed
- **Conflict Detection:** Two-phase (semantic filter + LLM verify)

---

## Next Session Quick Start

To continue implementation:

1. Read this document: `docs/MULTI_PERSPECTIVE_STATUS.md`
2. Check existing code: `src/perspective/`
3. Continue with Phase 2: Integration
4. Run tests: `pytest tests/unit/test_perspective.py -v`

---

## Contact & Resources

- **Technical Spec:** Original specification document
- **Architecture:** See diagrams above
- **API Design:** Phase 2 remaining work
- **Frontend Design:** Phase 3 remaining work