"""
Reasoning helpers for audit quiz generation and truth verification.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from src.audit_llm import LLMManager
from src.focus_roles import FOCUS_ROLES


def generate_quiz(
    context: str, llm_manager: LLMManager, focus_role: str = "beginner"
) -> List[str]:
    """
    Generate 3 deep reasoning questions from the provided context.
    """

    def _role_description(role_key: str) -> str:
        if role_key in FOCUS_ROLES:
            return FOCUS_ROLES[role_key]
        return FOCUS_ROLES["beginner"]

    def _clean_question(line: str) -> str:
        q = line.strip()
        if not q:
            return ""
        for prefix in ["1.", "2.", "3.", "Q1:", "Q2:", "Q3:", "-", "*"]:
            if q.startswith(prefix):
                q = q[len(prefix) :].strip()
        if not q:
            return ""
        if not q.endswith("?"):
            q = q + "?"
        return q

    def _is_deep_reasoning(q: str) -> bool:
        q_lower = q.lower().strip()
        if not q_lower.endswith("?"):
            return False
        if q_lower.startswith("what is ") or q_lower.startswith("define "):
            return False
        if q_lower.startswith("what are "):
            return False
        if "why" in q_lower or "how" in q_lower:
            return True
        return q_lower.startswith("explain ") or q_lower.startswith("compare ")

    def _style_hint(role_key: str) -> str:
        if role_key == "practical":
            return (
                "Focus on applying this in real systems: tradeoffs, steps, "
                "constraints, and implementation decisions."
            )
        if role_key == "advanced":
            return (
                "Focus on complex, challenging questions: deep reasoning, "
                "technical limits, edge cases, and synthesis across multiple concepts."
            )
        return "Focus on learning: connect causes to effects and explain mechanisms."

    limited_context = context[:4500] if len(context) > 4500 else context
    role_description = _role_description(focus_role)
    style_hint = _style_hint(focus_role)

    prompt = f"""You are {role_description}

Based on the text below, generate exactly 3 DEEP REASONING questions.
- Do NOT ask simple 'What is X?' definition questions.
- Prefer 'Why does X happen?' or 'How does Y affect Z?'.
- Every question must be answerable using ONLY the text below.
- One question per line.
- Each line must be a single question ending with '?'.
{style_hint}

Text:
{limited_context}

Questions:
"""

    logger = logging.getLogger("ALP")

    try:
        response = llm_manager.generate_text(prompt, max_tokens=200)
        candidates = []
        for line in response.split("\n"):
            q = _clean_question(line)
            if q:
                candidates.append(q)

        deduped: List[str] = []
        seen = set()
        for q in candidates:
            key = q.lower().strip()
            if key not in seen:
                seen.add(key)
                deduped.append(q)

        questions: List[str] = []
        for q in deduped:
            if _is_deep_reasoning(q):
                questions.append(q)
            if len(questions) == 3:
                break

        attempts = 0
        while len(questions) < 3 and attempts < 3:
            attempts += 1
            used = "\n".join(f"- {q}" for q in questions) if questions else "- (none)"
            regen_prompt = f"""You are {role_description}

Generate 1 NEW deep reasoning question (WHY/HOW) that is answerable ONLY from the text.
- Do NOT repeat any question listed in Already used.
- Output ONLY the question, nothing else.
- Must end with '?'.
{style_hint}

Already used:
{used}

Text:
{limited_context}

Question:
"""
            try:
                regen = llm_manager.generate_text(regen_prompt, max_tokens=80)
                first_line = regen.strip().split("\n", 1)[0]
                q = _clean_question(first_line)
                if not q or not _is_deep_reasoning(q):
                    continue
                key = q.lower().strip()
                if key in seen:
                    continue
                seen.add(key)
                questions.append(q)
            except Exception as e:
                logger.warning(f"Question regeneration failed: {str(e)}")
                break

        while len(questions) < 3:
            if focus_role == "practical":
                questions.append(
                    "How would you apply the key ideas in this text in a real system, and what constraints would matter most?"
                )
            elif focus_role in ("expert", "exam"):
                questions.append(
                    "Why would the approach described here fail in some edge cases, based on the text's assumptions and limits?"
                )
            else:
                questions.append(
                    "How do the main concepts in this text connect to each other, and why does that relationship matter?"
                )

        return questions[:3]
    except Exception as e:
        error_msg = f"Error generating quiz: {str(e)}"
        logger.error(error_msg)
        if focus_role == "practical":
            return [
                "How would you apply the key ideas in this text in a real system, and what constraints would matter most?",
                "Why might this approach be hard to implement in practice, based on the text?",
                "How would you validate that the approach works, using evidence described in the text?",
            ]
        if focus_role in ("expert", "exam"):
            return [
                "Why would the approach described here fail in some edge cases, based on the text's assumptions and limits?",
                "How do the text's assumptions constrain the validity of its conclusions, and why?",
                "How would you test the strongest counterexample implied by the text, and what result would refute it?",
            ]
        return [
            "Why does the text argue its main point is true, and what evidence does it use?",
            "How do the key concepts in the text influence each other, and why does that matter?",
            "Why might a common misunderstanding occur when reading this text, and how does the text address it?",
        ]


def verify_truth(
    answer: str, question: str, context: str, llm_manager: LLMManager
) -> Dict[str, Any]:
    """
    Verify that the answer is explicitly supported by the context text.
    """
    try:
        limited_context = context[:4000] if len(context) > 4000 else context

        explicit_prompt = f"""You are a fact-checker. Review the text below and answer ONLY Yes or No.

Question: {question}
Answer to verify: {answer}

Does the text explicitly state or directly support this answer?
Answer ONLY Yes if the exact claim is clearly stated in the text.
Answer ONLY No if the claim is not explicitly stated or contradicted.

Text:
{limited_context}

Answer (Yes or No only):"""

        try:
            explicit_response = llm_manager.generate_text(
                explicit_prompt, max_tokens=10
            )
            explicit_response = explicit_response.strip().lower()
            explicit_support = explicit_response.startswith("yes")
        except Exception as e:
            logging.getLogger("ALP").warning(f"Explicit verification failed: {str(e)}")
            explicit_support = False

        semantic_prompt = f"""You are a semantic analyzer. Review the text below and answer ONLY Yes or No.

Question: {question}
Answer: {answer}

Is the answer semantically consistent with the meaning of the text?
Consider paraphrasing and implied meaning, but not contradictions.
Answer Yes if the answer aligns with the text's overall meaning.
Answer No if the answer contradicts the text's meaning.

Text:
{limited_context}

Answer (Yes or No only):"""

        try:
            semantic_response = llm_manager.generate_text(
                semantic_prompt, max_tokens=10
            )
            semantic_response = semantic_response.strip().lower()
            semantic_consistency = semantic_response.startswith("yes")
        except Exception as e:
            logging.getLogger("ALP").warning(f"Semantic verification failed: {str(e)}")
            semantic_consistency = False

        conflict_prompt = f"""You are a conflict detector. Review the text below and answer ONLY Yes or No.

Question: {question}
Answer: {answer}

Does the text contain information that contradicts or conflicts with this answer?
Answer Yes if the text says something opposite or incompatible.
Answer No if the text is consistent or doesn't address the topic.

Text:
{limited_context}

Answer (Yes or No only):"""

        try:
            conflict_response = llm_manager.generate_text(
                conflict_prompt, max_tokens=10
            )
            conflict_response = conflict_response.strip().lower()
            has_conflicts = conflict_response.startswith("yes")
        except Exception as e:
            logging.getLogger("ALP").warning(f"Conflict detection failed: {str(e)}")
            has_conflicts = False

        truth_score = 0
        explanation_parts = []

        if explicit_support and not has_conflicts:
            truth_score = 3
            explanation_parts.append("Explicit textual support with no conflicts")
        elif semantic_consistency and not has_conflicts:
            truth_score = 2
            explanation_parts.append("Semantically consistent with text meaning")
        elif explicit_support and has_conflicts:
            truth_score = 1
            explanation_parts.append("Explicit support but conflicts detected")
        elif semantic_consistency and has_conflicts:
            truth_score = 1
            explanation_parts.append("Semantic consistency but conflicts detected")
        elif not has_conflicts:
            truth_score = 1
            explanation_parts.append("No direct support but no conflicts detected")
        else:
            truth_score = 0
            explanation_parts.append("No support and conflicts detected")

        explanation = "; ".join(explanation_parts)
        if has_conflicts:
            explanation += " (conflicts detected)"
        if explicit_support:
            explanation += " (explicit support)"
        elif semantic_consistency:
            explanation += " (semantic consistency)"

        return {
            "truth_score": truth_score,
            "explicit_support": explicit_support,
            "semantic_consistency": semantic_consistency,
            "has_conflicts": has_conflicts,
            "explanation": explanation,
            "error": None,
        }

    except Exception as e:
        error_msg = f"Error in truth verification: {str(e)}"
        logging.getLogger("ALP").error(error_msg)
        return {
            "truth_score": 0,
            "explicit_support": False,
            "semantic_consistency": False,
            "has_conflicts": True,
            "explanation": f"Verification failed: {str(e)}",
            "error": error_msg,
        }


def answer_quiz(
    questions: List[str], context: str, llm_manager: LLMManager
) -> List[Dict[str, Any]]:
    """
    Answer questions using only the provided context with truth verification.
    """
    limited_context = context[:5000] if len(context) > 5000 else context
    answers = []

    for question in questions:
        prompt = f"""Answer the following question using ONLY the provided context. If the information is not in the context, you must say "I don't know" or "The information is not provided in the context."

Context:
{limited_context}

Question: {question}

Answer (using ONLY the context above):
"""

        try:
            answer = llm_manager.generate_text(prompt, max_tokens=150)
            answer = answer.strip()

            is_valid = True
            uncertainty_phrases = [
                "i don't know",
                "not provided",
                "not in the context",
                "not mentioned",
                "cannot determine",
                "unclear",
            ]

            answer_lower = answer.lower()
            if any(phrase in answer_lower for phrase in uncertainty_phrases):
                is_valid = False

            truth_verification = verify_truth(answer, question, context, llm_manager)
            truth_score = truth_verification.get("truth_score", 0)

            answer_result = {
                "question": question,
                "answer": answer,
                "is_valid": is_valid,
                "truth_score": truth_score,
                "explicit_support": truth_verification.get("explicit_support", False),
                "semantic_consistency": truth_verification.get(
                    "semantic_consistency", False
                ),
                "has_conflicts": truth_verification.get("has_conflicts", False),
                "truth_explanation": truth_verification.get("explanation", ""),
                "verification_error": truth_verification.get("error", None),
            }

            if truth_score == 0 and is_valid:
                logging.getLogger("ALP").warning(
                    f"[AUDITOR] Fake Citation Detected: Question '{question}' has confident answer but no textual support"
                )
            elif truth_score == 1 and is_valid:
                logging.getLogger("ALP").warning(
                    f"[AUDITOR] Content Confusion: Question '{question}' has partial support with conflicts"
                )

            answers.append(answer_result)

        except Exception as e:
            error_msg = f"Error answering question '{question}': {str(e)}"
            logging.getLogger("ALP").warning(error_msg)
            answers.append(
                {
                    "question": question,
                    "answer": f"Error: {str(e)}",
                    "is_valid": False,
                    "truth_score": 0,
                    "explicit_support": False,
                    "semantic_consistency": False,
                    "has_conflicts": True,
                    "truth_explanation": f"Processing failed: {str(e)}",
                    "verification_error": error_msg,
                }
            )

    return answers
