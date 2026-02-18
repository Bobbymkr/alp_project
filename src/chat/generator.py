"""
ALP Chat Module - Generator
LLM-based answer generation for RAG pipeline.
"""

import asyncio
import logging
import time
from typing import Any, Dict, Optional

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False


class Generator:
    """
    LLM-based answer generator for RAG pipeline.

    Handles model loading, initialization, and text generation
    with support for both CPU and GPU (CUDA) devices.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize generator with configuration.

        Args:
            config: Configuration dictionary
            logger: Logger instance
        """
        self.config = config
        self.logger = logger

        model_config = config.get("model", {})
        self.temperature = model_config.get("llm_temperature", 0.1)
        self.max_tokens = model_config.get("llm_max_tokens", 512)

        self.llm_pipeline = None
        self.tokenizer = None
        self.device = None
        self.model_name = None

    def initialize(self) -> bool:
        """
        Load the AI language model.

        Returns:
            True if model loaded successfully, False otherwise
        """
        if not TRANSFORMERS_AVAILABLE:
            error_msg = "Transformers not available. Install with: pip install transformers torch"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

        try:
            from src.utils import get_device_and_model

            self.device, self.model_name = get_device_and_model()

            print(f"\n[INFO] Loading LLM model: {self.model_name}")
            print("   This may take a few minutes on first run...")

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name, trust_remote_code=True
            )

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            print("[PASS] Tokenizer loaded")

            print(f"   Downloading/loading model {self.model_name}...")
            print("   This may take several minutes on first run...")

            try:
                model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float16
                    if self.device == "cuda"
                    else torch.float32,
                    device_map=self.device if self.device == "cuda" else None,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                    resume_download=True,
                )
            except Exception:
                print("   Retrying with different settings...")
                model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float32,
                    trust_remote_code=True,
                    low_cpu_mem_usage=False,
                )

            if self.device == "cpu":
                model = model.to(self.device)

            print(f"[PASS] Model loaded on {self.device}")

            self.llm_pipeline = pipeline(
                "text-generation",
                model=model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                max_new_tokens=self.max_tokens,
                temperature=self.temperature,
                do_sample=True if self.temperature > 0 else False,
                top_p=0.95,
                repetition_penalty=1.15,
            )

            self.logger.info(f"LLM initialized: {self.model_name} on {self.device}")
            print("[PASS] LLM ready for questions\n")

            return True

        except Exception as e:
            error_msg = f"Error loading LLM: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def is_initialized(self) -> bool:
        """Check if generator is initialized."""
        return self.llm_pipeline is not None

    def generate_answer(self, prompt: str) -> str:
        """
        Synchronous wrapper for async generation.

        Args:
            prompt: Complete prompt with rules, context, and question

        Returns:
            Generated answer text
        """
        return asyncio.run(self.generate_answer_async(prompt))

    async def generate_answer_async(self, prompt: str) -> str:
        """
        Asynchronous answer generation using the AI model.

        Args:
            prompt: Complete prompt with rules, context, and question

        Returns:
            Generated answer text (without prompt)
        """
        if self.llm_pipeline is None:
            error_msg = "LLM not initialized"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

        try:
            if self.device == "cpu":
                print(
                    "[INFO] Generating answer (this may take 30-60 seconds on CPU)..."
                )

            start_time = time.time()

            response = self.llm_pipeline(
                prompt,
                max_new_tokens=self.max_tokens,
                temperature=self.temperature,
                do_sample=True if self.temperature > 0 else False,
                pad_token_id=self.tokenizer.eos_token_id,
            )

            generation_time = time.time() - start_time

            generated_text = response[0]["generated_text"]
            answer = generated_text[len(prompt) :].strip()

            self.logger.info(f"Answer generated in {generation_time:.2f}s")

            if self.device == "cpu":
                print(f"[PASS] Answer generated in {generation_time:.2f}s\n")

            return answer

        except Exception as e:
            error_msg = f"Error generating answer: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.

        Returns:
            Dictionary with model information
        """
        return {
            "model_name": self.model_name,
            "device": self.device,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "initialized": self.is_initialized(),
        }
