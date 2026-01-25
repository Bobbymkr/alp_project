"""
Audit Module for ALP
Version: 1.0 (Week 5 - Consistency Check)
Description: Verifies that the system actually learned from ingested documents
by generating quiz questions and evaluating answers using Llama 3.
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import yaml

# ChromaDB for document retrieval
try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available. Audit module will not work.")

# HuggingFace transformers for Llama 3
try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("transformers not available. LLM functionality will not work.")

# Import existing utilities
from src.focus_roles import FOCUS_ROLES
from src.utils import (
    check_rotation_needed,
    format_timestamp,
    get_device_and_model,
    rotate_pilot_logs,
)


class LLMManager:
    """
    Manages Llama 3 model for quiz generation and answer evaluation.

    Uses lazy initialization - model is only loaded when first needed.
    Reuses the same model instance for efficiency.

    This class is responsible for:
    - Initializing Llama 3 model (meta-llama/Meta-Llama-3-8B-Instruct)
    - Generating text with strict context-only prompts
    - Managing model lifecycle (lazy loading, reuse)
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize LLM manager.

        Week 5: Now uses flexible model selection based on hardware.
        Auto-detects CPU/GPU and selects appropriate model.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self.model = None
        self.tokenizer = None
        self.device = None

        # Week 5: Auto-detect device and select appropriate model
        detected_device, detected_model = get_device_and_model()

        # Override config with detected model (flexible strategy)
        self.model_name = detected_model
        self.detected_device = detected_device

        # Log the selection for transparency
        self.logger.info(
            f"Week 5 Flexible Mode: Device={detected_device}, Model={detected_model}"
        )

        # Load other settings from config
        model_config = config.get("model", {})
        self.temperature = model_config.get("llm_temperature", 0.1)
        self.max_tokens = model_config.get("llm_max_tokens", 512)

    def initialize_model(self) -> None:
        """
        Lazy load the Llama 3 model.

        Falls back to CPU if GPU unavailable.
        Only loads when first needed (lazy initialization).

        Implements fail-soft: logs errors but doesn't crash.
        """
        if self.model is not None:
            # Model already loaded
            return

        if not TRANSFORMERS_AVAILABLE:
            error_msg = "transformers not available. Cannot initialize LLM model."
            self.logger.error(error_msg)
            raise ImportError(error_msg)

        try:
            # Determine device (with fallback)
            if torch.cuda.is_available():
                self.device = "cuda"
                self.logger.info("Using CUDA for LLM")
            else:
                self.device = "cpu"
                self.logger.info("CUDA not available, using CPU for LLM")

            # Load tokenizer and model
            self.logger.info(f"Loading LLM model: {self.model_name} on {self.device}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None,
            )

            if self.device == "cpu":
                self.model = self.model.to(self.device)

            self.logger.info(f"LLM model loaded successfully on {self.device}")

        except Exception as e:
            error_msg = f"Error loading LLM model: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg) from e

    def generate_text(self, prompt: str, max_tokens: Optional[int] = None) -> str:
        """
        Generate text using the LLM model.

        Args:
            prompt: Input prompt for the model
            max_tokens: Maximum tokens to generate (uses config default if None)

        Returns:
            Generated text string

        Raises:
            RuntimeError: If model not initialized or generation fails
        """
        if self.model is None or self.tokenizer is None:
            self.initialize_model()

        try:
            # Tokenize input
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

            # Generate
            max_gen_tokens = max_tokens if max_tokens is not None else self.max_tokens
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs.input_ids,
                    max_new_tokens=max_gen_tokens,
                    temperature=self.temperature,
                    do_sample=True if self.temperature > 0 else False,
                    pad_token_id=self.tokenizer.eos_token_id,
                )

            # Decode output
            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Remove the prompt from the output
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt) :].strip()

            return generated_text

        except Exception as e:
            error_msg = f"Error generating text: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg) from e


def generate_quiz(
    context: str, llm_manager: LLMManager, focus_role: str = "beginner"
) -> List[str]:
    """
    Generate 3 deep reasoning questions from the provided context.

    Uses the selected focus role to guide question depth and style.

    Args:
        context: Text context to generate questions from
        llm_manager: Initialized LLMManager instance
        focus_role: Role key for guided question generation

    Returns:
        List of 3 question strings

    Raises:
        RuntimeError: If LLM generation fails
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
            return "Focus on applying this in real systems: tradeoffs, steps, constraints, and implementation decisions."
        if role_key == "advanced":
            return "Focus on complex, challenging questions: deep reasoning, technical limits, edge cases, and synthesis across multiple concepts."
        return "Focus on learning: connect causes to effects and explain mechanisms."

    # Limit context size to avoid token limits (first 4500 characters)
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

    This function implements the "Truth Check" mechanism to eliminate fake citations.
    It performs three layers of verification:
    1. Explicit claim verification (YES/NO)
    2. Semantic consistency check
    3. Conflict detection within source text

    Args:
        answer: The answer string to verify
        question: The original question asked
        context: The source text context
        llm_manager: Initialized LLMManager instance

    Returns:
        Dictionary with:
        - 'truth_score': int (0-3)
        - 'explicit_support': bool
        - 'semantic_consistency': bool
        - 'has_conflicts': bool
        - 'explanation': str
        - 'error': str (if error occurred)
    """
    try:
        # Limit context size for truth checking
        limited_context = context[:4000] if len(context) > 4000 else context

        # Layer 1: Explicit Claim Verification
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

        # Layer 2: Semantic Consistency Check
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

        # Layer 3: Conflict Detection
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

        # Calculate truth score (0-3) with conflict detection and partial credit logic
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
        elif explicit_support or semantic_consistency:
            truth_score = 1
            explanation_parts.append("Partial support with ambiguity")
        else:
            truth_score = 0
            explanation_parts.append("No textual support found")

        # Enhanced conflict detection: Check for mixed Yes/No responses
        if has_conflicts and (explicit_support or semantic_consistency):
            explanation_parts.append("Content confusion - mixed evidence")
            # Reduce score for severe conflicts
            if truth_score > 1:
                truth_score = 1

        # Build detailed explanation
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
    Answer questions using ONLY the provided context with truth verification.

    For each question, instructs Llama 3 to answer strictly from context.
    Then applies truth checking to eliminate fake citations.
    If information is not in context, model should say "I don't know".

    Args:
        questions: List of question strings
        context: Text context to answer from
        llm_manager: Initialized LLMManager instance

    Returns:
        List of dictionaries with enhanced truth verification data
    """
    # Limit context size
    limited_context = context[:5000] if len(context) > 5000 else context

    answers = []

    for question in questions:
        # Strict prompt to enforce context-only answers
        prompt = f"""Answer the following question using ONLY the provided context. If the information is not in the context, you must say "I don't know" or "The information is not provided in the context."

Context:
{limited_context}

Question: {question}

Answer (using ONLY the context above):
"""

        try:
            answer = llm_manager.generate_text(prompt, max_tokens=150)
            answer = answer.strip()

            # Check if answer indicates uncertainty (likely means context was insufficient)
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

            # NEW: Apply truth checking to eliminate fake citations
            truth_verification = verify_truth(answer, question, context, llm_manager)
            truth_score = truth_verification.get("truth_score", 0)

            # Enhanced result structure with truth verification data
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

            # Log truth check warnings for auditor awareness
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
            # Fail-soft: mark as invalid on error with truth check failure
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


def verify_document(
    file_hash: str,
    config: Dict[str, Any],
    logger: logging.Logger,
    focus_role: str = "beginner",
) -> Dict[str, Any]:
    """
    Verify a document by generating quiz questions and evaluating answers.

    This is the main audit function that:
    1. Retrieves document chunks from ChromaDB
    2. Generates 3 quiz questions from the context
    3. Answers each question using only the context
    4. Scores the results (0-3)
    5. Logs the report

    Args:
        file_hash: SHA256 hash of the document (used as document ID)
        config: Configuration dictionary
        logger: Logger instance for logging

    Returns:
        Dictionary with:
        - 'score': int (0-3)
        - 'total_questions': int (always 3)
        - 'status': str ('PASS', 'URGENT REVIEW', or 'ERROR')
        - 'questions': List of question/answer dictionaries
        - 'source_file': str (from metadata)
        - 'error': str (if error occurred)
    """
    if not CHROMADB_AVAILABLE:
        error_msg = "ChromaDB not available. Cannot verify document."
        logger.error(error_msg)
        return {
            "score": 0,
            "total_questions": 3,
            "status": "ERROR",
            "questions": [],
            "source_file": None,
            "error": error_msg,
        }

    if not TRANSFORMERS_AVAILABLE:
        error_msg = "transformers not available. Cannot verify document."
        logger.error(error_msg)
        return {
            "score": 0,
            "total_questions": 3,
            "status": "ERROR",
            "questions": [],
            "source_file": None,
            "error": error_msg,
        }

    try:
        # Initialize ChromaDB collection
        chroma_config = config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_directory = chroma_config.get("persist_directory", "data/chroma_db")

        client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
        collection = client.get_or_create_collection(name=collection_name)

        # Retrieve all chunks for this document
        logger.info(f"Retrieving document chunks for file_hash: {file_hash[:16]}...")
        results = collection.get(
            where={"file_hash": file_hash},
            limit=None,  # Get all chunks
        )

        if not results or not results.get("ids") or len(results["ids"]) == 0:
            error_msg = f"No chunks found for file_hash: {file_hash[:16]}..."
            logger.warning(error_msg)
            return {
                "score": 0,
                "total_questions": 3,
                "status": "ERROR",
                "questions": [],
                "source_file": None,
                "error": error_msg,
            }

        # Combine chunks into context
        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])

        # Get source_file from metadata (use first chunk's metadata)
        source_file = None
        if metadatas and len(metadatas) > 0:
            source_file = metadatas[0].get("source_file", None)

        # Combine all document texts
        context = "\n\n".join(documents)

        logger.info(f"Retrieved {len(documents)} chunks for verification")

        # Initialize LLM manager
        llm_manager = LLMManager(config, logger)

        # Generate quiz questions
        logger.info(f"Generating quiz questions (focus_role={focus_role})...")
        print("Generating questions... Please wait.", flush=True)
        questions = generate_quiz(context, llm_manager, focus_role=focus_role)

        # Answer questions
        logger.info("Answering quiz questions...")
        answers = answer_quiz(questions, context, llm_manager)

        # NEW: Enhanced scoring with truth verification
        # Calculate both traditional score and truth-based score
        traditional_score = sum(1 for ans in answers if ans.get("is_valid", False))
        truth_score = sum(ans.get("truth_score", 0) for ans in answers)
        total_questions = len(questions)

        # Use truth score as primary metric, fallback to traditional for compatibility
        final_score = truth_score if truth_score > 0 else traditional_score

        # Enhanced status determination with truth verification
        if final_score >= 6:  # Average truth score >= 2 per question
            status = "PASS"
        elif final_score >= 3:  # Average truth score >= 1 per question
            status = "REVIEW NEEDED"
        else:
            status = "URGENT REVIEW"

        # Log truth verification summary
        high_confidence = sum(1 for ans in answers if ans.get("truth_score", 0) >= 2)
        fake_citations = sum(
            1
            for ans in answers
            if ans.get("is_valid", False) and ans.get("truth_score", 0) == 0
        )

        if fake_citations > 0:
            logger.warning(
                f"[AUDITOR] Detected {fake_citations} fake citations out of {total_questions} questions"
            )

        logger.info(
            f"[AUDITOR] Truth Verification: {final_score}/9 possible, {high_confidence} high-confidence answers"
        )

        result = {
            "score": final_score,
            "traditional_score": traditional_score,
            "truth_score": truth_score,
            "total_questions": total_questions,
            "status": status,
            "questions": answers,
            "source_file": source_file,
            "error": None,
            "high_confidence_count": high_confidence,
            "fake_citation_count": fake_citations,
        }

        # Log report
        log_audit_report(result, file_hash, config, logger)

        logger.info(f"Audit complete: {result.score}/{total_questions} - {status}")
        return result

    except Exception as e:
        error_msg = f"Error verifying document: {str(e)}"
        logger.error(error_msg)
        return {
            "score": 0,
            "total_questions": 3,
            "status": "ERROR",
            "questions": [],
            "source_file": None,
            "error": error_msg,
        }


def log_audit_report(
    result: Dict[str, Any],
    file_hash: str,
    config: Dict[str, Any],
    logger: logging.Logger,
) -> None:
    """
    Log audit report to logs/audit_report.txt.

    Format: CSV-like structure with headers:
    Document Name,Date,File Hash,Score,Total Questions,Status,Source File

    Args:
        result: Audit result dictionary from verify_document()
        file_hash: SHA256 hash of the document
        config: Configuration dictionary
        logger: Logger instance for logging
    """
    report_file = "logs/audit_report.txt"

    # Ensure logs directory exists
    log_dir = os.path.dirname(report_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    try:
        # Extract document name from source_file
        source_file = result.get("source_file", "Unknown")
        document_name = os.path.basename(source_file) if source_file else "Unknown"

        # Prepare report line
        date_str = format_timestamp()
        score = result.get("score", 0)
        total_questions = result.get("total_questions", 3)
        status = result.get("status", "ERROR")

        # Format: Document Name,Date,File Hash,Score,Total Questions,Status,Source File
        report_line = f"{document_name},{date_str},{file_hash[:16]}...,{score},{total_questions},{status},{source_file}\n"

        # Check if file exists to write header
        file_exists = os.path.exists(report_file)

        # Append to report file
        with open(report_file, "a", encoding="utf-8") as f:
            # Write header if file is new
            if not file_exists:
                header = "Document Name,Date,File Hash,Score,Total Questions,Status,Source File\n"
                f.write(header)

            # Write report line
            f.write(report_line)

        logger.info(f"Audit report logged to {report_file}")

    except Exception as e:
        error_msg = f"Error logging audit report: {str(e)}"
        logger.warning(error_msg)


def write_log(message: str, level: str = "info") -> None:
    """
    Write a log entry to the auto-pilot log with size-based rotation.

    This function implements the hybrid rotation strategy:
    - Checks file size before each write
    - Triggers rotation when size limit exceeded
    - Uses structured logging format

    Args:
        message: The log message to write
        level: Log level (info, debug, audit)
    """
    try:
        # Load configuration
        with open("config.yaml", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        logs_config = config.get("logs", {})
        pilot_file = logs_config.get("pilot_file", "logs/auto_pilot_v1.log")
        max_size_mb = logs_config.get("max_file_size_mb", 500)

        # Check if rotation is needed
        if check_rotation_needed(pilot_file, max_size_mb):
            logging.getLogger("ALP").info(
                "[AUTO-PILOT] Log size limit reached, triggering rotation..."
            )
            rotate_pilot_logs()

        # Ensure logs directory exists
        log_dir = os.path.dirname(pilot_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)

        # Format log entry
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        level_upper = level.upper()
        log_entry = f"{timestamp} | {level_upper} | {message}\n"

        # Write to log file
        with open(pilot_file, "a", encoding="utf-8") as f:
            f.write(log_entry)

    except Exception as e:
        # Fail-soft: Log to regular logging if pilot logging fails
        logging.getLogger("ALP").warning(f"Failed to write to pilot log: {str(e)}")
