"""
LLM Prompts for Perspective Extraction

This module contains carefully crafted prompts for classifying
text chunks into perspectives (pro/con/neutral) using the
existing LLM infrastructure.

Design Principles:
1. Few-shot learning with clear examples
2. Structured JSON output for reliable parsing
3. Minimal token usage for efficiency
4. Clear instructions to prevent hallucination
"""

from typing import List, Optional

PERSPECTIVE_CLASSIFICATION_PROMPT = """You are a perspective analyzer. Your task is to classify text into perspectives.

DEFINITIONS:
- pro: Arguments supporting a position, idea, or action
- con: Arguments opposing a position, idea, or action
- neutral: Factual information without taking a stance
- viewpoint_a: A specific named perspective (e.g., "Keynesian economics")
- viewpoint_b: An alternative named perspective (e.g., "Austrian economics")

STANCE DEFINITIONS:
- supportive: Positively endorses the topic
- critical: Negatively evaluates the topic
- skeptical: Questions or doubts the topic
- neutral: No emotional stance, purely factual

EXAMPLES:

Text: "Investing in index funds provides broad market exposure at low cost, making it ideal for most investors."
Response: {{"perspective": "pro", "stance": "supportive", "confidence": 0.95, "topics": ["investing", "index funds"], "claims": ["low cost", "broad exposure", "ideal for most investors"]}}

Text: "Cryptocurrency is highly volatile and lacks regulatory oversight, posing significant risks for average investors."
Response: {{"perspective": "con", "stance": "critical", "confidence": 0.90, "topics": ["cryptocurrency", "risk", "regulation"], "claims": ["high volatility", "lack of oversight", "significant risks"]}}

Text: "The S&P 500 index tracks 500 large-cap US companies and was created in 1957."
Response: {{"perspective": "neutral", "stance": "neutral", "confidence": 0.98, "topics": ["S&P 500", "stock market"], "claims": ["tracks 500 companies", "created in 1957"]}}

Text: "Keynesian economics advocates for government spending to stimulate demand during recessions."
Response: {{"perspective": "viewpoint_a", "stance": "neutral", "confidence": 0.85, "viewpoint_name": "Keynesian economics", "topics": ["economics", "fiscal policy"], "claims": ["government spending stimulates demand"]}}

Text: "The Austrian school argues that government intervention distorts market signals and creates boom-bust cycles."
Response: {{"perspective": "viewpoint_b", "stance": "neutral", "confidence": 0.85, "viewpoint_name": "Austrian economics", "topics": ["economics", "market theory"], "claims": ["intervention distorts signals", "creates cycles"]}}

Now analyze the following text:

Text: "{text}"
Domain context: {domain_context}

Response:"""


BATCH_CLASSIFICATION_PROMPT = """You are a perspective analyzer. Classify each text chunk into a perspective.

PERSPECTIVES: pro (supporting), con (opposing), neutral (factual), viewpoint_a, viewpoint_b
STANCES: supportive, critical, skeptical, neutral

Respond with a JSON array. Each item must have:
- index: the chunk index (0-based)
- perspective: one of [pro, con, neutral, viewpoint_a, viewpoint_b]
- stance: one of [supportive, critical, skeptical, neutral]
- confidence: float between 0.0 and 1.0
- topics: array of relevant topic strings
- claims: array of main assertions (max 3)

Chunks to analyze:
{chunks}

Response as JSON array:"""


CONFLICT_VERIFICATION_PROMPT = """You are a contradiction analyzer. Determine if two statements truly contradict each other.

CONTRADICTION means: The statements make claims that cannot both be true about the same thing.
DIFFERENT_VIEWPOINT means: The statements express different opinions or focus on different aspects, but don't directly contradict.

Example CONTRADICTIONS:
- A: "Coffee is healthy and reduces disease risk" vs B: "Coffee is harmful and increases disease risk"
- A: "The policy will reduce unemployment" vs B: "The policy will increase unemployment"

Example DIFFERENT_VIEWPOINTS:
- A: "Coffee has antioxidants that may benefit health" vs B: "Coffee can cause anxiety in some people"
- A: "The policy may reduce unemployment long-term" vs B: "The policy has high short-term costs"

Statement A: {statement_a}
Statement B: {statement_b}

Respond with ONLY valid JSON:
{{"result": "CONTRADICT" or "DIFFERENT_VIEWPOINT", "confidence": 0.0-1.0, "reason": "brief explanation"}}"""


DOMAIN_EXTRACTION_PROMPT = """Extract domain tags and topics from the following text.

Domain tags are broad categories (e.g., "finance", "technology", "health", "politics").
Topics are specific subjects within the domain (e.g., "index funds", "machine learning", "nutrition").

Text: {text}

Respond with ONLY valid JSON:
{{"domains": ["domain1", "domain2"], "topics": ["topic1", "topic2"]}}"""


def build_classification_prompt(text: str, domain_context: Optional[str] = None) -> str:
    """
    Build a single-chunk classification prompt.

    Args:
        text: Text chunk to classify
        domain_context: Optional domain hint for better accuracy

    Returns:
        Formatted prompt string
    """
    return PERSPECTIVE_CLASSIFICATION_PROMPT.format(
        text=text, domain_context=domain_context or "General"
    )


def build_batch_prompt(chunks: List[str], domain_context: Optional[str] = None) -> str:
    """
    Build a batch classification prompt for multiple chunks.

    Args:
        chunks: List of text chunks to classify
        domain_context: Optional domain hint

    Returns:
        Formatted prompt string
    """
    formatted_chunks = "\n".join(
        f"[{idx}] {chunk[:500]}{'...' if len(chunk) > 500 else ''}"
        for idx, chunk in enumerate(chunks)
    )

    base_prompt = BATCH_CLASSIFICATION_PROMPT.format(chunks=formatted_chunks)

    if domain_context:
        base_prompt += f"\n\nDomain context: {domain_context}"

    return base_prompt


def build_conflict_prompt(statement_a: str, statement_b: str) -> str:
    """
    Build a conflict verification prompt.

    Args:
        statement_a: First statement
        statement_b: Second statement

    Returns:
        Formatted prompt string
    """
    return CONFLICT_VERIFICATION_PROMPT.format(
        statement_a=statement_a[:500], statement_b=statement_b[:500]
    )


def build_domain_extraction_prompt(text: str) -> str:
    """
    Build a domain/topic extraction prompt.

    Args:
        text: Text to extract domains and topics from

    Returns:
        Formatted prompt string
    """
    return DOMAIN_EXTRACTION_PROMPT.format(text=text[:1000])


PROMPT_TEMPLATES = {
    "classification": PERSPECTIVE_CLASSIFICATION_PROMPT,
    "batch": BATCH_CLASSIFICATION_PROMPT,
    "conflict": CONFLICT_VERIFICATION_PROMPT,
    "domain": DOMAIN_EXTRACTION_PROMPT,
}
