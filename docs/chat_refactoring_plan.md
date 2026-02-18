# Week 4 Refactoring Plan: src/chat.py

## Current State

| Metric | Value |
|--------|-------|
| Total Lines | 1,606 |
| Classes | 1 (ChatEngine) |
| Methods | 25 |
| Target | <300 lines per file |

## Method Distribution

| Category | Methods | Lines |
|----------|---------|-------|
| Init | 3 | ~150 |
| Retrieval | 6 | ~400 |
| Generation | 3 | ~200 |
| Context | 3 | ~150 |
| CLARA/Deep | 4 | ~300 |
| Perspectives | 5 | ~350 |
| Other | 1 | ~50 |

## Target Structure

```
src/
├── chat/
│   ├── __init__.py           # Export ChatEngine, create_chat_engine
│   ├── engine.py             # Main ChatEngine class (~150 lines)
│   ├── retriever.py          # Retrieval methods (~200 lines)
│   ├── generator.py          # LLM generation (~150 lines)
│   ├── context.py            # Context formatting (~100 lines)
│   ├── prompts.py            # Prompt templates (~100 lines)
│   └── perspectives.py       # Perspective methods (~200 lines)
│
├── clara/
│   ├── __init__.py
│   ├── engine.py             # Deep retrieval (~150 lines)
│   └── collection.py         # Deep collection management (~100 lines)
```

## Module Breakdown

### engine.py (~150 lines)
```python
class ChatEngine:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        # Initialize components from other modules
    
    def initialize(self):
        # Initialize ChromaDB
        
    def ask_question(self, query):
        # Main entry point - orchestrate retrieval and generation
```

### retriever.py (~200 lines)
```python
class Retriever:
    def __init__(self, chroma_client, config, logger):
        self.client = chroma_client
        ...
    
    def retrieve_context(self, query):
        # Main retrieval method
    
    def retrieve_hierarchical(self, query):
        # Hierarchical retrieval
    
    def filter_retrieved_chunks(self, chunks):
        # Filter and rank chunks
```

### generator.py (~150 lines)
```python
class Generator:
    def __init__(self, config, logger):
        self.llm = None
        ...
    
    def _initialize_llm(self):
        # Setup LLM
    
    def generate_answer(self, prompt):
        # Generate answer
    
    async def generate_answer_async(self, prompt):
        # Async generation
```

### context.py (~100 lines)
```python
class ContextFormatter:
    def format_context(self, chunks):
        # Format chunks into context string
    
    def format_response(self, answer, sources):
        # Format final response
```

### prompts.py (~100 lines)
```python
# Prompt templates

SYSTEM_PROMPT = \"\"\"
You are an AI assistant...
\"\"\"

def build_prompt(query, context):
    return f\"\"\"...
    \"\"\"

def build_synthesis_prompt(perspectives):
    return f\"\"\"...
    \"\"\"
```

### perspectives.py (~200 lines)
```python
class PerspectiveManager:
    def retrieve_with_perspectives(self, query):
        # Multi-perspective retrieval
    
    def _group_by_perspective(self, results):
        # Group results
    
    def _detect_conflicts_simple(self, perspectives):
        # Conflict detection
```

## Refactoring Steps

### Step 1: Create chat/ Directory

```bash
mkdir -p src/chat
touch src/chat/__init__.py
```

### Step 2: Extract Prompts (Day 1)

1. Move all prompt templates to `prompts.py`
2. Import in engine.py
3. Test prompts work

### Step 3: Extract Retriever (Day 2)

1. Create `Retriever` class
2. Move retrieval methods
3. Add to ChatEngine as composition

### Step 4: Extract Generator (Day 2)

1. Create `Generator` class
2. Move LLM initialization and generation
3. Add to ChatEngine as composition

### Step 5: Extract Context Formatting (Day 3)

1. Create `ContextFormatter` class
2. Move formatting methods
3. Test formatting

### Step 6: Extract Perspectives (Day 3)

1. Create `PerspectiveManager` class
2. Move perspective methods
3. Test perspective flow

### Step 7: Simplify ChatEngine (Day 4)

1. ChatEngine becomes orchestrator
2. Use composition for components
3. Test all functionality

### Step 8: Update Imports (Day 5)

1. Update all imports from `src.chat`
2. Test backward compatibility
3. Update documentation

## Composition Pattern

### Before
```python
class ChatEngine:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        # ... many initializations
    
    def retrieve_context(self, query):
        # 50 lines of code
    
    def generate_answer(self, prompt):
        # 30 lines of code
```

### After
```python
# In engine.py
from .retriever import Retriever
from .generator import Generator
from .context import ContextFormatter

class ChatEngine:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.retriever = Retriever(config, logger)
        self.generator = Generator(config, logger)
        self.formatter = ContextFormatter()
    
    def ask_question(self, query):
        chunks = self.retriever.retrieve_context(query)
        context = self.formatter.format_context(chunks)
        answer = self.generator.generate_answer(context)
        return self.formatter.format_response(answer, chunks)
```

## Testing Checklist

- [ ] ChatEngine initializes correctly
- [ ] Retrieval works
- [ ] Generation works
- [ ] Context formatting works
- [ ] Perspective retrieval works
- [ ] CLARA deep mode works
- [ ] All existing tests pass
- [ ] Import paths updated

## Estimated Effort

| Task | Hours |
|------|-------|
| Create directory structure | 0.5 |
| Extract prompts | 1 |
| Extract retriever | 2 |
| Extract generator | 1.5 |
| Extract context formatter | 1 |
| Extract perspectives | 2 |
| Simplify ChatEngine | 1 |
| Update imports | 1 |
| Testing | 2 |
| **Total** | **12 hours** |
