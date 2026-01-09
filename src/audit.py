"""
Audit Module for ALP
Version: 1.0 (Week 5 - Consistency Check)
Description: Verifies that the system actually learned from ingested documents
by generating quiz questions and evaluating answers using Llama 3.
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import logging
import os
from typing import Dict, Any, Optional, List
from datetime import datetime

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
    from transformers import AutoTokenizer, AutoModelForCausalLM
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("transformers not available. LLM functionality will not work.")

# Import existing utilities
from src.utils import format_timestamp, get_device_and_model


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
        self.logger.info(f"Week 5 Flexible Mode: Device={detected_device}, Model={detected_model}")
        
        # Load other settings from config
        model_config = config.get('model', {})
        self.temperature = model_config.get('llm_temperature', 0.1)
        self.max_tokens = model_config.get('llm_max_tokens', 512)
    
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
                self.device = 'cuda'
                self.logger.info("Using CUDA for LLM")
            else:
                self.device = 'cpu'
                self.logger.info("CUDA not available, using CPU for LLM")
            
            # Load tokenizer and model
            self.logger.info(f"Loading LLM model: {self.model_name} on {self.device}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == 'cuda' else torch.float32,
                device_map='auto' if self.device == 'cuda' else None
            )
            
            if self.device == 'cpu':
                self.model = self.model.to(self.device)
            
            self.logger.info(f"LLM model loaded successfully on {self.device}")
            
        except Exception as e:
            error_msg = f"Error loading LLM model: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg)
    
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
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode output
            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Remove the prompt from the output
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):].strip()
            
            return generated_text
            
        except Exception as e:
            error_msg = f"Error generating text: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg)


def generate_quiz(context: str, llm_manager: LLMManager) -> List[str]:
    """
    Generate 3 specific questions from the provided context.
    
    Uses Llama 3 to analyze the context and create questions that can
    be answered from the text.
    
    Args:
        context: Text context to generate questions from
        llm_manager: Initialized LLMManager instance
        
    Returns:
        List of 3 question strings
        
    Raises:
        RuntimeError: If LLM generation fails
    """
    # Limit context size to avoid token limits (first 5000 characters)
    limited_context = context[:5000] if len(context) > 5000 else context
    
    prompt = f"""Based on the following text, generate exactly 3 specific questions that can be answered from this text.

Text:
{limited_context}

Generate exactly 3 questions, one per line. Each question should be specific and answerable from the text above.

Questions:
"""
    
    try:
        response = llm_manager.generate_text(prompt, max_tokens=200)
        
        # Parse questions from response
        questions = []
        for line in response.split('\n'):
            line = line.strip()
            # Remove numbering if present (e.g., "1. ", "Q1: ", etc.)
            if line:
                # Remove common prefixes
                for prefix in ['1.', '2.', '3.', 'Q1:', 'Q2:', 'Q3:', '-', '*']:
                    if line.startswith(prefix):
                        line = line[len(prefix):].strip()
                if line and line.endswith('?'):
                    questions.append(line)
                elif line and not line.endswith('?'):
                    # Add question mark if missing
                    questions.append(line + '?')
        
        # Ensure we have exactly 3 questions
        while len(questions) < 3:
            questions.append(f"Question {len(questions) + 1} about the text?")
        
        return questions[:3]
        
    except Exception as e:
        error_msg = f"Error generating quiz: {str(e)}"
        logging.getLogger('ALP').error(error_msg)
        # Return default questions on error (fail-soft)
        return [
            "What is the main topic of this text?",
            "What are the key points mentioned?",
            "What details are provided in the text?"
        ]


def answer_quiz(questions: List[str], context: str, llm_manager: LLMManager) -> List[Dict[str, Any]]:
    """
    Answer questions using ONLY the provided context.
    
    For each question, instructs Llama 3 to answer strictly from context.
    If information is not in context, model should say "I don't know".
    
    Args:
        questions: List of question strings
        context: Text context to answer from
        llm_manager: Initialized LLMManager instance
        
    Returns:
        List of dictionaries with 'question', 'answer', and 'is_valid' keys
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
                "unclear"
            ]
            
            answer_lower = answer.lower()
            if any(phrase in answer_lower for phrase in uncertainty_phrases):
                is_valid = False
            
            answers.append({
                'question': question,
                'answer': answer,
                'is_valid': is_valid
            })
            
        except Exception as e:
            error_msg = f"Error answering question '{question}': {str(e)}"
            logging.getLogger('ALP').warning(error_msg)
            # Fail-soft: mark as invalid on error
            answers.append({
                'question': question,
                'answer': f"Error: {str(e)}",
                'is_valid': False
            })
    
    return answers


def verify_document(file_hash: str, config: Dict[str, Any], logger: logging.Logger) -> Dict[str, Any]:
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
            'score': 0,
            'total_questions': 3,
            'status': 'ERROR',
            'questions': [],
            'source_file': None,
            'error': error_msg
        }
    
    if not TRANSFORMERS_AVAILABLE:
        error_msg = "transformers not available. Cannot verify document."
        logger.error(error_msg)
        return {
            'score': 0,
            'total_questions': 3,
            'status': 'ERROR',
            'questions': [],
            'source_file': None,
            'error': error_msg
        }
    
    try:
        # Initialize ChromaDB collection
        chroma_config = config.get('chromadb', {})
        collection_name = chroma_config.get('collection_name', 'alp_knowledge_base')
        persist_directory = chroma_config.get('persist_directory', 'data/chroma_db')
        
        client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
        collection = client.get_or_create_collection(name=collection_name)
        
        # Retrieve all chunks for this document
        logger.info(f"Retrieving document chunks for file_hash: {file_hash[:16]}...")
        results = collection.get(
            where={"file_hash": file_hash},
            limit=None  # Get all chunks
        )
        
        if not results or not results.get('ids') or len(results['ids']) == 0:
            error_msg = f"No chunks found for file_hash: {file_hash[:16]}..."
            logger.warning(error_msg)
            return {
                'score': 0,
                'total_questions': 3,
                'status': 'ERROR',
                'questions': [],
                'source_file': None,
                'error': error_msg
            }
        
        # Combine chunks into context
        documents = results.get('documents', [])
        metadatas = results.get('metadatas', [])
        
        # Get source_file from metadata (use first chunk's metadata)
        source_file = None
        if metadatas and len(metadatas) > 0:
            source_file = metadatas[0].get('source_file', None)
        
        # Combine all document texts
        context = "\n\n".join(documents)
        
        logger.info(f"Retrieved {len(documents)} chunks for verification")
        
        # Initialize LLM manager
        llm_manager = LLMManager(config, logger)
        
        # Generate quiz questions
        logger.info("Generating quiz questions...")
        questions = generate_quiz(context, llm_manager)
        
        # Answer questions
        logger.info("Answering quiz questions...")
        answers = answer_quiz(questions, context, llm_manager)
        
        # Score results (count valid answers)
        score = sum(1 for ans in answers if ans.get('is_valid', False))
        total_questions = len(questions)
        
        # Determine status
        if score >= 2:
            status = 'PASS'
        else:
            status = 'URGENT REVIEW'
        
        result = {
            'score': score,
            'total_questions': total_questions,
            'status': status,
            'questions': answers,
            'source_file': source_file,
            'error': None
        }
        
        # Log report
        log_audit_report(result, file_hash, config, logger)
        
        logger.info(f"Audit complete: {score}/{total_questions} - {status}")
        return result
        
    except Exception as e:
        error_msg = f"Error verifying document: {str(e)}"
        logger.error(error_msg)
        return {
            'score': 0,
            'total_questions': 3,
            'status': 'ERROR',
            'questions': [],
            'source_file': None,
            'error': error_msg
        }


def log_audit_report(result: Dict[str, Any], file_hash: str, config: Dict[str, Any], 
                     logger: logging.Logger) -> None:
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
        source_file = result.get('source_file', 'Unknown')
        document_name = os.path.basename(source_file) if source_file else 'Unknown'
        
        # Prepare report line
        date_str = format_timestamp()
        score = result.get('score', 0)
        total_questions = result.get('total_questions', 3)
        status = result.get('status', 'ERROR')
        
        # Format: Document Name,Date,File Hash,Score,Total Questions,Status,Source File
        report_line = f"{document_name},{date_str},{file_hash[:16]}...,{score},{total_questions},{status},{source_file}\n"
        
        # Check if file exists to write header
        file_exists = os.path.exists(report_file)
        
        # Append to report file
        with open(report_file, 'a', encoding='utf-8') as f:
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

