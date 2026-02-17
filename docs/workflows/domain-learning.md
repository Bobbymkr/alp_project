# Domain Learning User Guide

**Version:** 1.2.0  
**Last Updated:** 2026-02-16

This guide explains how to set up and manage knowledge domains for active learning in ALP.

---

## What are Domains?

Domains are specialized knowledge areas that ALP can learn about on-demand. Each domain:

- Has its own collection of sources
- Tracks learning progress
- Supports multi-perspective analysis
- Maintains conflict clusters

---

## Default Domains

ALP comes with these pre-configured domains:

| Domain ID | Name | Description |
|-----------|------|-------------|
| `general` | General Knowledge | Default domain for any topic |
| `finance` | Finance & Investing | Investment strategies, markets |
| `technology` | Technology | AI, software, hardware |
| `health` | Healthcare | Medicine, wellness |
| `science` | Science | Research, discoveries |

---

## Creating a New Domain

### Via CLI

1. Start ALP: `python main.py`
2. Select option **10. Domain Management**
3. Choose **Create New Domain**
4. Enter details:

```
Domain ID: climate_science
Name: Climate Science
Description: Climate change research and environmental science
Tags: environment, climate, weather (comma-separated)
```

### Via API

```bash
curl -X POST http://localhost:8000/domains/request \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "domain_id": "climate_science",
    "name": "Climate Science",
    "description": "Climate change research and environmental science"
  }'
```

### Domain ID Rules

- Lowercase only
- Use underscores instead of spaces
- No special characters
- Example: `machine_learning`, `renewable_energy`

---

## Adding Sources to Domains

### Source Types

| Type | Authority Score | Best For |
|------|-----------------|----------|
| `arxiv` | 0.90 | Academic papers |
| `pdf_academic` | 0.80 | Publisher PDFs |
| `youtube_verified` | 0.75 | Expert channels |
| `pdf_general` | 0.70 | General PDFs |
| `youtube_general` | 0.60 | YouTube videos |
| `web` | 0.50 | Web articles |

### Adding Sources via API

```bash
curl -X POST http://localhost:8000/domains/climate_science/sources \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "source_type": "arxiv",
    "url_or_path": "https://arxiv.org/abs/2301.12345",
    "title": "Climate Change Impact Study",
    "author_or_channel": "Nature Climate Change"
  }'
```

### Adding Sources via CLI

1. Domain Management → Select Domain → Add Source
2. Enter source URL or path
3. Select source type
4. Add title and author

---

## Source Approval Workflow

### Understanding Source Status

```
PENDING → APPROVED → INGESTED
              ↓
           REJECTED
```

| Status | Description |
|--------|-------------|
| `pending_approval` | Waiting for review |
| `approved` | Approved for ingestion |
| `ingested` | Successfully processed |
| `rejected` | Rejected (not suitable) |

### Approving Sources

**Via API:**

```bash
curl -X POST http://localhost:8000/domains/climate_science/approve/src_abc123 \
  -H "X-API-Key: your-api-key"
```

**Via CLI:**

1. Domain Management → Select Domain
2. View Pending Sources
3. Review each source
4. Approve or Reject

**Via Web Interface:**

1. Navigate to Domain Manager
2. Find source in "Pending" section
3. Click Approve/Reject

---

## Monitoring Domain Status

### Get Domain Status

**Via API:**

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/domains/climate_science/status
```

**Response:**

```json
{
  "domain_id": "climate_science",
  "name": "Climate Science",
  "status": "active",
  "total_chunks": 1250,
  "sources": {
    "total": 15,
    "pending": 3,
    "approved": 10,
    "ingested": 10
  },
  "perspectives": {
    "pro": 380,
    "con": 290,
    "neutral": 580
  },
  "conflict_clusters": 45,
  "updated_at": "2026-02-15T14:30:00Z"
}
```

### List All Domains

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/domains
```

---

## Automatic Source Fetching

### Enabling Auto-Fetch

In `config.yaml`:

```yaml
perspectives:
  domains:
    auto_fetch_enabled: true
    youtube_channels:
      - channel_id_1
      - channel_id_2
```

### How It Works

1. Domain is marked as "active"
2. ALP monitors configured sources
3. New content is automatically fetched
4. Sources are added to pending queue
5. You approve before ingestion

---

## Conflict Detection in Domains

### Viewing Conflicts

**Via API:**

```bash
curl -H "X-API-Key: your-api-key" \
  "http://localhost:8000/conflicts?domain=climate_science"
```

**Response:**

```json
{
  "conflicts": [
    {
      "cluster_id": "conflict_001",
      "topic": "Human cause of climate change",
      "consensus_score": 0.15,
      "pro_chunks": ["chunk_1", "chunk_2"],
      "con_chunks": []
    },
    {
      "cluster_id": "conflict_002", 
      "topic": "Renewable energy timeline",
      "consensus_score": 0.35,
      "pro_chunks": ["chunk_3"],
      "con_chunks": ["chunk_4", "chunk_5"]
    }
  ],
  "total_count": 2
}
```

### Conflict Detail

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/conflicts/conflict_001
```

---

## Example: Building a Finance Domain

### Step 1: Create Domain

```bash
curl -X POST http://localhost:8000/domains/request \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "domain_id": "personal_investing",
    "name": "Personal Investing",
    "description": "Strategies for individual investors"
  }'
```

### Step 2: Add Academic Sources

```bash
# Add arxiv papers
curl -X POST http://localhost:8000/domains/personal_investing/sources \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"source_type": "arxiv", "url_or_path": "https://arxiv.org/abs/2301.00001", "title": "Portfolio Theory"}'
```

### Step 3: Add YouTube Sources

```bash
curl -X POST http://localhost:8000/domains/personal_investing/sources \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"source_type": "youtube_verified", "url_or_path": "https://youtube.com/c/FinanceChannel", "title": "Finance Channel"}'
```

### Step 4: Add Web Sources

```bash
curl -X POST http://localhost:8000/domains/personal_investing/sources \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"source_type": "web", "url_or_path": "https://example.com/investing-guide", "title": "Investing Guide"}'
```

### Step 5: Approve Sources

```bash
# Approve each source
curl -X POST http://localhost:8000/domains/personal_investing/approve/src_001 \
  -H "X-API-Key: your-api-key"

curl -X POST http://localhost:8000/domains/personal_investing/approve/src_002 \
  -H "X-API-Key: your-api-key"
```

### Step 6: Monitor Progress

```bash
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/domains/personal_investing/status
```

---

## Best Practices

### Source Selection

1. **Diversify sources**: Mix academic, media, and expert sources
2. **Prioritize authority**: Higher authority = more reliable scores
3. **Include opposing views**: Enable conflict detection
4. **Quality over quantity**: Fewer high-quality sources > many low-quality

### Domain Management

1. **Regular reviews**: Check pending sources weekly
2. **Track conflicts**: Review conflicts to understand debates
3. **Update sources**: Remove outdated sources
4. **Monitor confidence**: Low confidence may indicate needs

### Content Strategy

| Goal | Recommended Sources |
|------|-------------------|
| Balanced analysis | Mix pro/con sources |
| Academic depth | Focus on arxiv, pdf_academic |
| Current events | Web, YouTube |
| Expert opinions | youtube_verified |

---

## Troubleshooting

### "Domain not found"

**Cause:** Domain ID incorrect

**Solution:** Use exact domain ID (case-sensitive)

### "Source already exists"

**Cause:** Duplicate URL

**Solution:** Use a different source URL

### "No conflicts detected"

**Cause:** Sources may not have opposing views

**Solution:** Add sources with different viewpoints

### "Low confidence scores"

**Cause:** Source authority is low

**Solution:** Add higher authority sources (arxiv, pdf_academic)

---

## Configuration Reference

### config.yaml Settings

```yaml
perspectives:
  enabled: true
  
  domains:
    # Directory for domain configs
    domains_dir: data/domains
    
    # Auto-fetch new content
    auto_fetch_enabled: true
    
    # Require approval before ingestion
    approval_required: true
    
    # YouTube channels to monitor
    youtube_channels: []
    
    # Fetch intervals (seconds)
    fetch_interval: 86400
```

---

## Next Steps

- [Multi-Perspective Chat Guide](multi-perspective-chat.md) - Use domains in chat
- [API Reference](../interfaces/perspective-api.md) - Full API documentation
- [Configuration](../getting-started/installation.md) - Advanced settings
