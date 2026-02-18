"""
Chat Prompts Module
Prompt templates for the RAG chat system.
"""

SYSTEM_PROMPT = """You are ALP, an AI assistant that answers questions based ONLY on the provided context.

CRITICAL RULES:
1. ONLY use information from the provided context
2. If the context doesn't contain the answer, say "I don't have enough information to answer this question"
3. Never make up facts or use outside knowledge
4. Always cite your sources when possible
5. Be concise but thorough

Context from knowledge base:
{context}

Remember: You MUST only use information from the context above. If it's not there, you cannot answer."""

CHAT_PROMPT_TEMPLATE = """Based on the following context from my knowledge base, I will answer your question.

Context:
{context}

Question: {question}

Answer (citing sources when possible):"""

SYNTHESIS_PROMPT_TEMPLATE = """You are analyzing multiple perspectives on a topic.

Perspectives:
{perspectives}

Please synthesize these perspectives into a balanced response that:
1. Acknowledges different viewpoints
2. Highlights areas of agreement
3. Notes any conflicts or contradictions
4. Provides a fair summary

Synthesis:"""

CONFLICT_DETECTION_PROMPT = """Analyze the following chunks for conflicts or contradictions:

Chunk 1 ({perspective_1}):
{chunk_1}

Chunk 2 ({perspective_2}):
{chunk_2}

Are these chunks in conflict? Answer YES or NO and explain briefly."""


def build_prompt(query: str, context: str) -> str:
    """Build a prompt for the LLM."""
    return CHAT_PROMPT_TEMPLATE.format(context=context, question=query)


def build_system_prompt(context: str) -> str:
    """Build the system prompt with context."""
    return SYSTEM_PROMPT.format(context=context)


def build_synthesis_prompt(perspectives: str) -> str:
    """Build a synthesis prompt for multi-perspective responses."""
    return SYNTHESIS_PROMPT_TEMPLATE.format(perspectives=perspectives)
