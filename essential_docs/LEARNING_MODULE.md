# ALP Autonomous Learning Module

## Overview

The Autonomous Learning Module is ALP's key differentiator - a complete self-directed learning system that can accept learning goals, discover relevant resources, extract insights, and track progress automatically.

**Location**: `src/learning/`

**Key Philosophy**: Zero-Retention - Raw content is deleted after extracting insights, only learned knowledge remains.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        AUTONOMOUS LEARNING SYSTEM                        │
└─────────────────────────────────────────────────────────────────────────┘

     USER                  ALP SYSTEM                   EXTERNAL SOURCES
       │                        │                              │
       │  Create Goal          │                              │
       │  "Master DeFi         │                              │
       │   yield strategies   │                              │
       │   in 30 days"         │                              │
       ├──────────────────────>│                              │
       │                       │                              │
       │               ┌──────▼──────┐                       │
       │               │ Goal Engine │                       │
       │               │  (State     │                       │
       │               │  Machine)   │                       │
       │               └──────┬──────┘                       │
       │                       │                              │
       │                       │ LLM Decomposition           │
       │                       ├──────────────────────────────>│
       │                       │<─────────────────────────────│
       │                       │ Sub-topics, Search Queries  │
       │                       │                              │
       │               ┌───────▼────────┐                    │
       │               │Goal Decomposer │                    │
       │               │ (LLM-powered)  │                    │
       │               └───────┬────────┘                    │
       │                       │                              │
       │                       │ Discovery                    │
       │                       ├──────────────────────────────>│
       │                       │      ┌──────────┐           │
       │                       │      │ arXiv    │           │
       │                       │<─────┼──────────┼───────────┤
       │                       │      │ YouTube  │           │
       │                       │<─────┼──────────┤           │
       │                       │      │ Podcasts │           │
       │                       │<─────┴──────────┘           │
       │                       │ Resources Found              │
       │                       │                              │
       │               ┌───────▼────────┐                    │
       │               │ Approval Queue │                    │
       │               └───────┬────────┘                    │
       │                       │                              │
       │  Approve/Reject       │                              │
       │<──────────────────────┤                              │
       │                       │                              │
       │                       │ Processing                   │
       │                       ├──────────────────────────────>│
       │                       │   (Extract → Chunk → Embed)  │
       │                       │<─────────────────────────────│
       │                       │ Insights Extracted           │
       │               ┌───────▼────────┐                    │
       │               │LearningProcessor│                   │
       │               │ (Extract Insights│                   │
       │               │  Delete Raw)    │                   │
       │               └───────┬────────┘                    │
       │                       │                              │
       │  View Progress        │                              │
       │<──────────────────────┤                              │
       │                       │                              │
```

---

## Core Components

### 1. Goal Engine (`goal_engine.py`)

Manages the complete lifecycle of a learning goal through a state machine.

#### State Machine

```
┌─────────┐
│ active  │◄──────────────────────┐
└────┬────┘                       │
     │                            │
┌────▼────┐                       │
│ paused  │───────────────────────┘
└────┬────┘
     │
┌────▼────────────────────┐
│ completed │ failed │
└─────────────────────────┘
```

#### Goal States

| State | Description |
|-------|-------------|
| `ACTIVE` | Goal is being worked on |
| `PAUSED` | Goal temporarily paused |
| `COMPLETED` | Goal finished successfully |
| `FAILED` | Goal failed (deadline or evaluation) |

#### Goal Creation

```python
goal = await engine.create_goal(
    description="Master DeFi yield strategies",
    deadline=datetime.now() + timedelta(days=30),
    domains=["finance"]
)
```

**Validation Rules**:
- Description: minimum 10 characters
- Deadline: must be in the future
- Domains: must be from (technology, finance, health, business)

#### Progress Tracking

```python
# Progress percentage
progress_percent = (resources_consumed / resources_total) * 100

# Increment as resources are learned
await engine.increment_progress(goal.id)
```

---

### 2. Goal Decomposer (`goal_decomposer.py`)

Uses LLM to transform a high-level goal into a structured learning plan.

#### LLM Output

```json
{
    "sub_topics": [
        "Yield farming basics",
        "Liquidity pools explained",
        "Impermanent loss mitigation",
        "DeFi aggregators",
        "Risk management strategies"
    ],
    "search_queries": [
        "DeFi yield farming tutorial",
        "What is liquidity pool",
        "Impermanent loss calculator",
        "Best DeFi aggregators 2024",
        "DeFi risk assessment"
    ],
    "priority_order": [0, 2, 1, 3, 4],
    "estimated_resources": 15,
    "reasoning": "Starting with fundamentals..."
}
```

#### Features

- Multiple JSON parsing strategies (robustness)
- Fallback decomposition if LLM fails
- Refinement capability for iterative improvement

---

### 3. Resource Discovery (`discovery/`)

Finds relevant learning resources from multiple sources.

#### Supported Sources

| Source | Client | Capabilities |
|--------|--------|--------------|
| arXiv | `arxiv_client.py` | Academic paper search |
| YouTube | `youtube_client.py` | Video discovery |
| Podcasts | `podcast_client.py` | Episode discovery |

#### Discovery Process

```python
resources = await finder.discover_for_goal(goal)
```

1. Gets decomposition's search queries
2. Searches each source in parallel
3. Deduplicates by URL and title
4. Calculates relevance scores
5. Adds to approval queue

---

### 4. Learning Processor (`learning_processor.py`)

Transforms approved resources into learned knowledge.

#### Processing Pipeline

```
┌────────────┐    ┌──────────┐    ┌────────────┐    ┌─────────────┐
│  Extract   │───▶│  Chunk   │───▶│  Embed     │───▶│  Extract    │
│  Content   │    │  Content │    │  Embeddings│    │  Insights   │
└────────────┘    └──────────┘    └────────────┘    └─────────────┘
       │                                                   │
       ▼                                                   ▼
┌────────────┐    ┌──────────┐    ┌────────────┐    ┌────────────┐
│   Store    │◀───│ ChromaDB │◀───│  Vector    │◀───│    LLM     │
│  to DB     │    │  Store   │    │  Storage   │    │  Analysis  │
└────────────┘    └──────────┘    └────────────┘    └────────────┘
       │
       ▼
┌────────────┐
│   Delete   │  ← ZERO-RETENTION
│   Raw      │
│  Content   │
└────────────┘
```

#### Insight Extraction

LLM extracts structured insights:

```json
{
    "key_insights": [
        "Yield farming involves staking crypto to earn rewards",
        "Liquidity pools automate trading without intermediaries",
        "Impermanent loss is a key risk in DeFi"
    ],
    "action_items": [
        "Start with small amounts on established protocols",
        "Use impermanent loss calculators before providing liquidity"
    ],
    "decision_frameworks": [
        "If APY > risk-free rate × 2, evaluate carefully"
    ],
    "cross_references": [
        "Related to: Blockchain fundamentals",
        "Related to: Risk management"
    ],
    "confidence": 0.85
}
```

#### Zero-Retention

After extracting insights:
1. Delete all raw content
2. Log deletion for audit
3. Only learned metadata + insights remain

---

### 5. Database (`database.py`)

SQLite storage using async SQLAlchemy.

#### Schema

| Table | Purpose |
|-------|---------|
| `goals` | Learning goals with deadline, status, progress |
| `goal_decompositions` | LLM-generated sub-topics and search queries |
| `approved_sources` | Trusted sources (YouTube channels, arXiv categories) |
| `discovered_resources` | Resources found during discovery |
| `resource_goal_mapping` | Many-to-many between resources and goals |
| `processing_jobs` | Async job tracking |
| `learned_resources` | Extracted insights |
| `evaluation_sessions` | Learning evaluation benchmarks |
| `deletion_log` | Zero-retention audit trail |

---

## End-to-End Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. USER CREATES GOAL                                                   │
│ "Master DeFi yield strategies in 30 days"                              │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. GOAL ENGINE                                                          │
│ - Validates goal (description, deadline, domains)                     │
│ - Creates Goal record with ACTIVE status                              │
│ - Calls GoalDecomposer                                                │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. GOAL DECOMPOSER                                                     │
│ Uses LLM to generate:                                                  │
│ - 5-8 sub-topics: ["Yield farming basics", "Liquidity pools", ...]   │
│ - 10-15 search queries: ["DeFi yield farming tutorial", ...]         │
│ - priority_order, estimated_resources                                │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 4. RESOURCE FINDER                                                     │
│ - Gets approved sources from DB                                       │
│ - Searches arXiv, YouTube, podcasts in parallel                      │
│ - Deduplicates results                                                │
│ - Calculates relevance scores                                         │
│ - Adds to approval queue (auto-approve if from trusted source)        │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 5. APPROVAL QUEUE                                                     │
│ Resources wait for approval (or auto-approve)                         │
│ User can manually approve/reject                                      │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 6. LEARNING PROCESSOR                                                 │
│ For each approved resource:                                           │
│ 1. Extract content (PDF, audio, video, web)                         │
│ 2. Chunk into semantic units                                          │
│ 3. Generate embeddings → store in ChromaDB                            │
│ 4. Extract insights via LLM (key_insights, action_items, etc.)        │
│ 5. Store learned metadata in DB                                        │
│ 6. DELETE raw content (zero-retention)                                │
│ 7. Increment goal progress                                            │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 7. INSIGHTS AGGREGATION                                               │
│ GoalEngine.add_insights() accumulates:                                │
│ - All key_insights from learned resources                             │
│ - All action_items                                                    │
│ - Updates progress_percent                                            │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 8. EVALUATION (optional)                                              │
│ Benchmark evaluation via evaluator.py                                  │
│ Tests recall, comprehension, application                              │
│ Marks goal as COMPLETED or FAILED                                    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## CLI Commands

The learning module provides CLI commands:

```bash
# Goals
/goal add "Master DeFi yield strategies" --deadline 2024-03-15 --domains finance
/goal list --status active
/goal status <goal_id>
/goal pause <goal_id>
/goal resume <goal_id>

# Sources
/source add youtube --identifier "UCabcd123" --name "Finematics" --auto-learn
/source list
/source remove <source_id>

# Queue
/queue show
/queue approve <resource_id>
/queue reject <resource_id>
/queue approve-all

# Learning
/learn status
/learn insights <goal_id>

# Evaluation
/eval run <goal_id>
/eval history <goal_id>
```

---

## Configuration

Settings in `config.yaml`:

```yaml
# Domain learning settings
perspectives:
  domains:
    domains_dir: data/domains
    auto_fetch_enabled: true
    approval_required: true
    youtube_channels: []
```

---

## Key Features

| Feature | Description |
|---------|-------------|
| **Goal Setting** | Define what to learn with deadline |
| **Automatic Planning** | LLM decomposes into sub-topics |
| **Multi-Source Discovery** | arXiv, YouTube, Podcasts |
| **Smart Approval** | Auto-approve trusted sources |
| **Insight Extraction** | LLM extracts actionable insights |
| **Zero-Retention** | Deletes raw content after learning |
| **Progress Tracking** | Real-time progress monitoring |
| **Evaluation** | Benchmark testing |
| **State Machine** | Active → Paused → Completed/Failed |

---

## Use Cases

### 1. Academic Research
```
Goal: "Understand quantum computing basics in 60 days"
- Decomposes into: Quantum mechanics, Qubits, Quantum gates, Algorithms
- Discovers: arXiv papers, MIT lectures, textbooks
- Extracts: Key concepts, formulas, learning path
```

### 2. Professional Development
```
Goal: "Learn React Native development in 45 days"
- Decomposes into: JavaScript basics, React, Native components, APIs
- Discovers: YouTube tutorials, courses, documentation
- Extracts: Code patterns, best practices, common pitfalls
```

### 3. Investment Research
```
Goal: "Analyze cryptocurrency market trends in 30 days"
- Decomposes into: Market indicators, Trading strategies, Risk factors
- Discovers: Research papers, podcasts, news sources
- Extracts: Key indicators, recommended strategies
```

---

## API Endpoints

The learning module is accessible via API:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/domains` | GET | List all domains |
| `/domains/request` | POST | Request new domain |
| `/domains/{id}/status` | GET | Domain status |
| `/domains/{id}/sources` | POST | Add source to domain |
| `/domains/{id}/approve/{source_id}` | POST | Approve source |

---

## Testing

```bash
# Run learning module tests
pytest tests/learning/

# Run specific test
pytest tests/learning/test_goal_engine.py

# Run with coverage
pytest tests/learning/ --cov=src.learning
```

---

## File Structure

```
src/learning/
├── __init__.py
├── cli.py                 # CLI commands
├── database.py            # SQLite manager
├── models.py              # SQLAlchemy models
├── goal_engine.py         # Goal state machine
├── goal_decomposer.py     # LLM decomposition
├── learning_processor.py  # Content → insights
├── evaluator.py           # Learning evaluation
├── queue_manager.py       # Approval queue
├── source_manager.py      # Source management
├── extraction/            # Insight extraction
│   └── __init__.py
├── discovery/            # Resource discovery
│   ├── __init__.py
│   ├── base.py           # Base client
│   ├── arxiv_client.py
│   ├── youtube_client.py
│   ├── podcast_client.py
│   └── resource_finder.py
├── scraping/             # Web scraping
│   └── __init__.py
└── transcription/        # Audio transcription
    └── __init__.py
```

---

## Summary

The Autonomous Learning Module transforms ALP from a simple document Q&A system into a comprehensive learning assistant:

1. **Goal-Driven**: User defines what to learn
2. **Automatic Planning**: LLM creates learning path
3. **Multi-Source Discovery**: Finds relevant resources
4. **Insight Extraction**: Converts content to knowledge
5. **Zero-Retention**: Privacy-focused (deletes raw data)
6. **Progress Tracking**: Monitors learning progress
7. **Evaluation**: Validates learning outcomes

This is the key differentiator that makes ALP a true "Learning Partner" rather than just a Q&A system.
