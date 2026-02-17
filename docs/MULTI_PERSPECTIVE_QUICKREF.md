# Multi-Perspective System - Quick Reference

## Status: Phase 3 Complete ✅

### What's Built

| Module | File | Purpose |
|--------|------|---------|
| Models | `src/perspective/models.py` | Data structures |
| Prompts | `src/perspective/prompts.py` | LLM prompts |
| Extractor | `src/perspective/extractor.py` | Perspective classification |
| Confidence | `src/perspective/confidence.py` | Statistical scoring |
| Conflict | `src/perspective/conflict.py` | Contradiction detection |
| Domain | `src/perspective/domain.py` | Knowledge domains |
| Integration | `src/perspective/integration.py` | Pipeline hooks |

### Frontend Components

| Component | File | Purpose |
|-----------|------|---------|
| ConfidenceBar | `frontend-v2/src/components/alp-confidence-bar.ts` | Visual confidence 0-100% |
| ConflictCard | `frontend-v2/src/components/alp-conflict-card.ts` | Pro vs Con display |
| PerspectivesPanel | `frontend-v2/src/components/alp-perspectives-panel.ts` | Sidebar with filtering |
| DomainManager | `frontend-v2/src/components/alp-domain-manager.ts` | Domain & source management |

### API Endpoints

| Endpoint | Purpose |
|----------|---------|
| `POST /chat/perspectives` | Multi-perspective chat |
| `GET /domains` | List all domains |
| `POST /domains/request` | Request new domain |
| `GET /domains/{id}/status` | Domain status |
| `POST /domains/{id}/sources` | Add source |
| `POST /domains/{id}/approve/{source_id}` | Approve source |
| `GET /conflicts` | List conflicts |
| `GET /conflicts/{id}` | Conflict details |

### Key Classes

```python
# Data models
PerspectiveMetadata    # Chunk perspective info
SourceAuthority        # Source quality scores
ConflictCluster        # Pro/con groupings
DomainConfig           # Domain configuration

# Services
PerspectiveExtractor   # LLM-based classification
ConfidenceCalculator   # Statistical confidence
ConflictDetector       # Find contradictions
DomainRegistry         # Manage domains
```

### Confidence Formula

```
confidence = 
    vector_similarity * 0.25 +
    source_authority * 0.30 +
    extraction_quality * 0.25 +
    perspective_clarity * 0.20
```

### Source Authority Scores

| Source | Base Score | Boost |
|--------|------------|-------|
| arXiv | 0.90 | +citations |
| YouTube Verified | 0.75 | +educational |
| YouTube General | 0.60 | - |
| PDF Academic | 0.80 | +publisher |
| PDF General | 0.70 | - |
| Web | 0.50 | - |

### Perspective Types

- `pro` - Supporting arguments
- `con` - Opposing arguments
- `neutral` - Factual information
- `viewpoint_a` - Named perspective (e.g., Keynesian)
- `viewpoint_b` - Alternative perspective (e.g., Austrian)

### Stance Types

- `supportive` - Positively endorses
- `critical` - Negatively evaluates
- `skeptical` - Questions/doubts
- `neutral` - No emotional stance

## What's Next

### Phase 4: Testing
- [ ] Integration tests
- [ ] E2E tests
- [ ] Documentation

## Usage - Frontend

```typescript
import { AlpPerspectivesPanel, AlpConfidenceBar, AlpDomainManager, getAPIClient } from './main';

// Multi-perspective chat
const client = getAPIClient();
const response = await client.sendPerspectiveChat(
  "What are the pros and cons of index funds?",
  "finance"
);

// Display confidence bar
const bar = document.createElement('alp-confidence-bar');
bar.confidence = 0.86;

// Display perspectives panel
const panel = document.createElement('alp-perspectives-panel');
panel.data = response;

// Display domain manager
const manager = document.createElement('alp-domain-manager');
```

## Run Tests

```bash
cd alp_project
python -m pytest tests/unit/test_perspective.py -v
```

## Config Location

`config.yaml` → `perspectives:` section

## Data Directories

- `data/domains/` - Domain YAML configs
- `data/perspective_cache/` - Extraction cache