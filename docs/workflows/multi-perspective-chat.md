# Multi-Perspective Chat User Guide

**Version:** 1.2.0  
**Last Updated:** 2026-02-16

This guide explains how to use the Multi-Perspective Chat feature in ALP.

---

## What is Multi-Perspective Chat?

Multi-Perspective Chat transforms ALP from a standard Q&A system into an Active Knowledge Partner that:

- Presents **multiple viewpoints** on any topic (pro/con/neutral)
- **Detects conflicts** between opposing perspectives
- Provides **confidence scores** for each perspective
- Gives you **balanced decision support** with statistical backing

---

## Enabling Multi-Perspective Mode

### Via Configuration

Ensure `config.yaml` has:

```yaml
features:
  perspectives_enabled: true

perspectives:
  enabled: true
  confidence_threshold: 0.6
```

### Via CLI

When prompted in the main menu, select option **9. Multi-Perspective Chat**.

### Via Web Interface

Navigate to the Chat page. Multi-perspective mode is enabled by default when the feature is active.

---

## Using Multi-Perspective Chat

### CLI Usage

1. Start the ALP CLI: `python main.py`
2. Select option **9. Multi-Perspective Chat**
3. Enter your question

Example questions:
- "What are the pros and cons of index funds?"
- "Is AI dangerous for society?"
- "Should education be free for everyone?"

### Web Interface Usage

1. Open the web interface (default: http://localhost:3000)
2. Navigate to Chat
3. Type your question
4. View results with:
   - **Pro arguments** (supporting the topic)
   - **Con arguments** (opposing the topic)
   - **Neutral perspectives** (balanced views)
   - **Confidence bars** showing reliability of each perspective

---

## Understanding the Results

### Confidence Scores

Each perspective has a confidence score (0.0 - 1.0):

| Score | Meaning |
|-------|---------|
| 0.8 - 1.0 | High confidence - strong evidence |
| 0.6 - 0.8 | Medium confidence - good evidence |
| 0.4 - 0.6 | Low confidence - limited evidence |
| 0.0 - 0.4 | Very low confidence - weak evidence |

**Confidence Formula:**
```
confidence = (vector_similarity × 0.25) + 
             (source_authority × 0.30) + 
             (extraction_quality × 0.25) + 
             (perspective_clarity × 0.20)
```

### Source Authority Scores

| Source Type | Authority Score |
|-------------|-----------------|
| arxiv | 0.90 |
| pdf_academic | 0.80 |
| youtube_verified | 0.75 |
| pdf_general | 0.70 |
| youtube_general | 0.60 |
| web | 0.50 |

### Conflict Detection

When ALP detects opposing viewpoints on the same topic:

- **Consensus Score**: 0.0 = total conflict, 1.0 = full agreement
- Conflict cards show both sides with their supporting evidence

---

## Filtering Perspectives

### CLI

After receiving a response, you can filter:

```
Filter options:
1. Show all perspectives
2. Show pro arguments only
3. Show con arguments only
4. Show conflicts only
5. Show high confidence only (>0.8)
```

### Web Interface

Use the perspective filter sidebar:

1. Click the filter icon or "Perspectives" panel
2. Toggle perspectives on/off:
   - ☑ Pro
   - ☑ Con
   - ☑ Neutral
3. Filter by confidence threshold

---

## Domain-Specific Queries

You can restrict analysis to a specific domain:

### CLI

```
Enter domain (optional, press Enter to skip): finance
```

### API

```json
{
  "query": "What are the risks?",
  "domain": "finance"
}
```

Available domains:
- `finance` - Financial investments
- `health` - Healthcare and medicine
- `technology` - Tech and AI
- `science` - Scientific topics

---

## Example Sessions

### Example 1: Investment Decision

```
User: What are the pros and cons of index funds?

ALP Response:
══════════════════════════════════════════════════════════

SYNTHESIS: Index funds offer a balance of low costs and 
diversification, but have limitations in flexibility.

──────────────────────────────────────────────────────────
PRO ARGUMENTS (Confidence: 82%)
──────────────────────────────────────────────────────────
✓ Low expense ratios (0.92 confidence)
  Source: finance_guide.pdf, p.12
  
✓ Broad market diversification (0.88 confidence)  
  Source: investment_handbook.pdf, p.45
  
✓ Historically outperforms active management (0.78 confidence)
  Source: arxiv paper #2301.12345

──────────────────────────────────────────────────────────
CON ARGUMENTS (Confidence: 75%)
──────────────────────────────────────────────────────────
⚠ Limited flexibility (0.81 confidence)
  Source: investment_analysis.pdf, p.23
  
⚠ Cannot beat the market (0.72 confidence)
  Source: critique_article.pdf

──────────────────────────────────────────────────────────
CONFLICTS DETECTED (2)
──────────────────────────────────────────────────────────
Conflict: Index fund flexibility
  Consensus: 0.35 (significant disagreement)
  
Conflict: Market beating potential
  Consensus: 0.42 (moderate disagreement)
```

### Example 2: Controversial Topic

```
User: Is AI dangerous?

ALP Response:
══════════════════════════════════════════════════════════

SYNTHESIS: AI presents significant opportunities and risks.
Expert opinion is divided on the severity and timeline of threats.

──────────────────────────────────────────────────────────
PERSPECTIVE BREAKDOWN
──────────────────────────────────────────────────────────
Pro (Benefits): 45% of sources
Con (Risks): 38% of sources
Neutral: 17% of sources

──────────────────────────────────────────────────────────
CONFLICTS DETECTED
──────────────────────────────────────────────────────────
Timeline of AI threats: Consensus 0.28
  - Some experts warn of immediate risks
  - Others see AGI as decades away
```

---

## Troubleshooting

### "Perspective module not available"

**Cause:** Feature not enabled in config.yaml

**Solution:**
1. Edit `config.yaml`
2. Set `features.perspectives_enabled: true`
3. Restart ALP

### Low confidence scores

**Cause:** Insufficient source material

**Solution:**
1. Add more sources to the domain
2. Try a broader query
3. Use a different domain filter

### No conflicts detected

**Cause:** Sources may not have conflicting viewpoints

**Solution:**
1. Add diverse sources (academic, news, opinions)
2. Check if domain has enough chunks

---

## API Integration

### Using cURL

```bash
curl -X POST http://localhost:8000/chat/perspectives \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"query": "What are the pros and cons of cryptocurrency?", "domain": "finance"}'
```

### Using Python

```python
import requests

response = requests.post(
    "http://localhost:8000/chat/perspectives",
    headers={"X-API-Key": "your-api-key"},
    json={
        "query": "What are the pros and cons of index funds?",
        "domain": "finance"
    }
)

data = response.json()
print(f"Dominant perspective: {data['dominant_perspective']}")
print(f"Has conflicts: {data['has_conflicts']}")
```

---

## Best Practices

1. **Ask balanced questions**: "What are the pros and cons..." works better than "Why is X good?"

2. **Use domains**: Specify domains for focused analysis

3. **Check confidence**: Higher confidence = more reliable

4. **Review conflicts**: Conflicts highlight areas of debate

5. **Add diverse sources**: More perspectives = better analysis

---

## Next Steps

- [Domain Learning Guide](domain-learning.md) - Learn how to add custom knowledge domains
- [API Reference](../interfaces/perspective-api.md) - Full API documentation
