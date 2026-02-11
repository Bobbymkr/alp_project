# Chat & Q&A Guide

Master the art of asking questions and getting accurate answers from ALP.

## How Chat Works

1. **Query Processing:** Your question is converted to an embedding
2. **Retrieval:** ALP searches for similar chunks in ChromaDB
3. **Context Building:** Top matches are formatted into context
4. **Generation:** LLM generates answer using only the context
5. **Citation:** Sources are listed with relevance scores

## Starting a Chat Session

### CLI

```bash
python main.py
# Select option 2: "Chat with Knowledge Base"
```

### API

```bash
curl -X POST http://localhost:8000/chat \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"question": "Your question?"}'
```

### Web UI

1. Open http://localhost:3000
2. Click "Chat" tab
3. Type question in input box
4. Press Enter or click Send

## Asking Effective Questions

### ✅ Good Questions

**Specific:**
```
"What are the three types of machine learning mentioned in the textbook?"
```

**Contextual:**
```
"According to Chapter 5, what is backpropagation and how does it work?"
```

**Comparative:**
```
"What is the difference between supervised and unsupervised learning?"
```

**Procedural:**
```
"What are the steps to implement a neural network according to the guide?"
```

### ❌ Poor Questions

**Too vague:**
```
"Tell me about AI"
```

**No context:**
```
"Why?"
```

**Outside knowledge base:**
```
"What is the weather today?" (ALP only knows your documents)
```

## Question Types That Work Well

### 1. Definition Questions

```
"What is [term] according to the document?"

Example: "What is deep learning as defined in the AI textbook?"
```

### 2. Explanation Questions

```
"How does [concept] work?"

Example: "How does gradient descent optimization work?"
```

### 3. Comparison Questions

```
"What is the difference between [A] and [B]?"

Example: "What is the difference between CNN and RNN architectures?"
```

### 4. List Questions

```
"What are the [number] types of [topic]?"

Example: "What are the five layers of the OSI model?"
```

### 5. Procedure Questions

```
"What are the steps to [task]?"

Example: "What are the steps to train a machine learning model?"
```

### 6. Evidence-Based Questions

```
"What evidence supports [claim]?"

Example: "What evidence supports using dropout regularization?"
```

## Understanding Citations

Every answer includes source citations:

```
📚 Sources:
  1. ai_textbook.pdf (Page 42) - Relevance: 95%
  2. ml_guide.pdf (Page 15) - Relevance: 88%
  3. ai_textbook.pdf (Page 44) - Relevance: 85%
```

### Reading Citations

- **File name:** Which document contains the information
- **Page number:** Where to find it
- **Relevance score:** How closely it matches your question (0-100%)

### Relevance Score Guide

- **90-100%:** Highly relevant, very reliable
- **70-89%:** Relevant, good source
- **50-69%:** Somewhat relevant, verify information
- **<50%:** Weak match, may not answer question

## Follow-Up Questions

ALP maintains conversation context for follow-ups:

```
You: What is machine learning?
ALP: [Explains ML basics]

You: What are the types?
ALP: [Lists supervised, unsupervised, reinforcement - 
      understands you're asking about ML types]

You: Give me an example of supervised learning
ALP: [Provides specific example]
```

**Tips for follow-ups:**
- Use pronouns ("it", "they") referring to previous topic
- Be explicit if changing topic: "Now, about something else..."
- Ask clarifying questions: "Can you explain that more?"

## Handling "I Don't Know" Responses

If ALP responds with "I don't know based on the provided context":

### Causes

1. **No relevant documents** - Haven't ingested content on this topic
2. **Information not in documents** - Topic covered but not this specific detail
3. **Query too vague** - Question doesn't match document content

### Solutions

1. **Rephrase your question:**
   ```
   ❌ "Tell me about neural networks"
   ✅ "What are the activation functions used in neural networks?"
   ```

2. **Add context:**
   ```
   "According to the deep learning chapter, what is backpropagation?"
   ```

3. **Check what documents you have:**
   ```bash
   python main.py
   # Select option 5: "Show Dashboard"
   ```

4. **Ingest relevant documents:**
   ```bash
   # Add documents on the topic
   cp ~/Downloads/ml_chapter.pdf data/new_books/
   python main.py
   # Select option 1: "Ingest New Books"
   ```

## Advanced Chat Features

### Exporting Conversations

**CLI:** Conversations logged to `logs/chat_history.json`

**API:** Store responses programmatically

**Web UI:** Click "Export" to save as PDF/Markdown

### Multi-Turn Conversations

Keep context across multiple questions:

```python
# API example with context
import requests

conversation = []

questions = [
    "What is machine learning?",
    "What are the types?",
    "Give me an example of supervised learning"
]

for question in questions:
    response = requests.post(
        "http://localhost:8000/chat",
        headers={"X-API-Key": "your-key"},
        json={
            "question": question,
            "conversation_history": conversation
        }
    )
    
    result = response.json()
    print(f"Q: {question}")
    print(f"A: {result['answer']}\n")
    
    # Update context
    conversation.append({
        "question": question,
        "answer": result['answer']
    })
```

### Filtering by Document

Focus search on specific documents:

```python
# Query with document filter
response = requests.post(
    "http://localhost:8000/chat",
    headers={"X-API-Key": "your-key"},
    json={
        "question": "What is backpropagation?",
        "filter": {
            "source_file": "deep_learning_textbook.pdf"
        }
    }
)
```

## Chat Best Practices

### 1. Start Broad, Then Narrow

```
You: What is covered in the machine learning course?
ALP: [Overview of course topics]

You: Tell me more about neural networks specifically
ALP: [Detailed explanation]

You: What activation functions are discussed?
ALP: [Specific list]
```

### 2. Verify Important Information

Always check citations for critical information:

```
You: What is the recommended learning rate?
ALP: The recommended learning rate is 0.01

You: Which document states this?
ALP: [Check citation - Page 35 of optimization_guide.pdf]
```

### 3. Use Document Names

Helps ALP focus on specific sources:

```
"According to the AI textbook, what is..."
"In the research paper, what does it say about..."
"The lecture notes mention... can you explain?"
```

### 4. Break Complex Questions

Split complex queries into simpler ones:

```
❌ "Explain machine learning, deep learning, and neural networks 
     and how they relate to AI"

✅ "What is machine learning?"
✅ "How is deep learning different from machine learning?"
✅ "What role do neural networks play?"
```

### 5. Check Multiple Sources

Ask same question different ways to verify:

```
"What is backpropagation?"
"How does backpropagation work?"
"Explain the backpropagation algorithm"
```

## Common Chat Patterns

### Pattern 1: Study Session

```
You: What are the key concepts in Chapter 3?
ALP: [Lists concepts]

You: Explain [first concept]
ALP: [Detailed explanation]

You: Give me an example
ALP: [Example]

You: Now explain [second concept]
...
```

### Pattern 2: Research Verification

```
You: What does the paper claim about X?
ALP: [Answer with citation]

You: What evidence supports this claim?
ALP: [Evidence from paper]

You: Are there any limitations mentioned?
ALP: [Limitations section]
```

### Pattern 3: Comparison Study

```
You: What are the pros of approach A?
ALP: [Pros list]

You: What are the cons of approach A?
ALP: [Cons list]

You: How does approach B differ?
ALP: [Comparison]

You: Which is recommended in the guide?
ALP: [Recommendation with citation]
```

## Troubleshooting Chat Issues

### Problem: Irrelevant Answers

**Solutions:**
1. Rephrase question to be more specific
2. Check if you have relevant documents
3. Verify citations make sense
4. Try keyword variations

### Problem: Missing Citations

**Cause:** Config setting

**Fix:**
```yaml
rag:
  include_citations: true
```

### Problem: Slow Responses

**Solutions:**
1. Reduce retrieval_top_k (fewer chunks)
2. Use GPU for LLM
3. Enable caching
4. Check system resources

### Problem: Repetitive Answers

**Cause:** Similar questions in conversation history

**Fix:** Clear conversation or start new session

## Performance Tips

### Speed Up Responses

1. **Reduce chunks retrieved:**
   ```yaml
   rag:
     retrieval_top_k: 3  # Default is 5
   ```

2. **Use smaller LLM:**
   ```yaml
   model:
     llm_model_name: "TinyLlama/TinyLlama-1.1B"
   ```

3. **Enable response caching:**
   ```yaml
   features:
     cache_responses: true
   ```

### Improve Answer Quality

1. **Increase context:**
   ```yaml
   rag:
     retrieval_top_k: 10
   ```

2. **Lower temperature (more focused):**
   ```yaml
   model:
     llm_temperature: 0.0  # Default is 0.1
   ```

3. **Enable strict mode:**
   ```yaml
   rag:
     strict_mode: true
   ```

## Next Steps

👉 [Batch Processing](batch-processing.md) - Process multiple questions
👉 [API Examples](../interfaces/api-examples.md) - Build chat applications
👉 [Configuration Reference](../configuration/config-reference.md) - Customize chat behavior
