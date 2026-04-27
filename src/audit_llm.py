"""
LLM utilities for the audit workflow.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    torch = None
    AutoModelForCausalLM = None
    AutoTokenizer = None
    TRANSFORMERS_AVAILABLE = False
    logging.warning("transformers not available. LLM functionality will not work.")

from src.utils import get_device_and_model


class LLMManager:
    """
    Manages the audit LLM for quiz generation and answer evaluation.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.model = None
        self.tokenizer = None
        self.device: Optional[str] = None

        detected_device, detected_model = get_device_and_model()
        self.model_name = detected_model
        self.detected_device = detected_device

        self.logger.info(
            f"Week 5 Flexible Mode: Device={detected_device}, Model={detected_model}"
        )

        model_config = config.get("model", {})
        self.temperature = model_config.get("llm_temperature", 0.1)
        self.max_tokens = model_config.get("llm_max_tokens", 512)

    def initialize_model(self) -> None:
        """Lazy load the underlying LLM."""
        if self.model is not None:
            return

        if not TRANSFORMERS_AVAILABLE:
            error_msg = "transformers not available. Cannot initialize LLM model."
            self.logger.error(error_msg)
            raise ImportError(error_msg)

        try:
            if torch.cuda.is_available():
                self.device = "cuda"
                self.logger.info("Using CUDA for LLM")
            else:
                self.device = "cpu"
                self.logger.info("CUDA not available, using CPU for LLM")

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
        """Generate text with the audit LLM."""
        if self.model is None or self.tokenizer is None:
            self.initialize_model()

        try:
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
            max_gen_tokens = max_tokens if max_tokens is not None else self.max_tokens

            with torch.no_grad():
                outputs = self.model.generate(
                    inputs.input_ids,
                    max_new_tokens=max_gen_tokens,
                    temperature=self.temperature,
                    do_sample=True if self.temperature > 0 else False,
                    pad_token_id=self.tokenizer.eos_token_id,
                )

            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt) :].strip()

            return generated_text

        except Exception as e:
            error_msg = f"Error generating text: {str(e)}"
            self.logger.error(error_msg)
            raise RuntimeError(error_msg) from e
