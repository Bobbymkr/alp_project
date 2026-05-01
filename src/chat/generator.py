"""
ALP Chat Module - Generator
LLM-based answer generation for RAG pipeline.

Supports two backends:
- OllamaGenerator: Production-quality Ollama API integration (recommended)
- LegacyGenerator: DialoGPT via HuggingFace Transformers (fallback)

Use create_generator(config, logger) to get the right one automatically.

Author: Anika (Lead Backend Engineer)
Phase: 1 — Foundation
"""

import asyncio
import logging
import time
from typing import Any, Dict, Optional

from src.interfaces.factories import create_llm_client
from src.interfaces.llm_client import ABCLLMClient, LLMConfig

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    from src.chat.ollama_client import OllamaClientError

    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False


# ──────────────────────────────────────────────────────────
# OllamaGenerator — Production Backend (Phase 1)
# ──────────────────────────────────────────────────────────


class OllamaGenerator:
    """
    LLM answer generator using Ollama API.

    This is the recommended generator for ALP. It connects to a local
    Ollama instance running models like Llama3:8b or Phi3:mini.

    Supports instruction-following generation with system prompts,
    streaming, and async operation.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize OllamaGenerator from ALP config.

        Args:
            config: Full ALP configuration dictionary.
            logger: Logger instance.
        """
        self.config = config
        self.logger = logger
        self.client: Optional[ABCLLMClient] = None

        llm_config = config.get("llm", {})
        self.temperature = llm_config.get("temperature", 0.1)
        self.max_tokens = llm_config.get("max_tokens", 2048)
        self.model_name = llm_config.get("model_name", "phi3:mini")
        self._initialized = False

    def initialize(self) -> bool:
        """
        Connect to Ollama and verify the model is available.

        Returns:
            True if Ollama is reachable and the model is ready.
        """
        try:
            self.client = create_llm_client(self.config)

            mode_text = (
                "CLOUD (Auth)"
                if getattr(self.client, "api_key", None)
                else "LOCAL (No Auth)"
            )
            base_url = getattr(self.client, "base_url", "unknown")
            print(f"\n[INFO] Connecting to {mode_text} Ollama at {base_url}...")

            if not getattr(self.client, "health_check", lambda: False)():
                print(
                    f"[FAIL] Cannot connect to Ollama at {base_url}\n"
                    f"  Please ensure Ollama is running: ollama serve"
                )
                self.logger.error(f"Ollama health check failed at {base_url}")
                return False

            print("[PASS] Ollama connection verified")

            # Check if model is available
            if not self.client.is_model_available(self.model_name):
                print(
                    f"[WARN] Model '{self.model_name}' not found.\n"
                    f"  Pull it with: ollama pull {self.model_name}"
                )
                self.logger.warning(f"Model {self.model_name} not available")
                # Don't fail — model can be pulled later
                # But mark as initialized since Ollama itself is working

            self._initialized = True
            self.logger.info(f"OllamaGenerator initialized: model={self.model_name}")
            print(f"[PASS] OllamaGenerator ready (model: {self.model_name})\n")
            return True

        except Exception as e:
            error_msg = f"Error initializing OllamaGenerator: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def is_initialized(self) -> bool:
        """Check if generator is initialized."""
        return self._initialized and self.client is not None

    def generate_answer(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Synchronous answer generation using Ollama.

        Args:
            prompt: The user prompt / question with context.
            system_prompt: Optional system prompt override.

        Returns:
            Generated answer text.
        """
        if not self.is_initialized():
            error_msg = "OllamaGenerator not initialized"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

        try:
            start_time = time.time()

            response = self.client.generate(
                prompt=prompt,
                config=LLMConfig(
                    model=self.model_name,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                ),
                system_prompt=system_prompt,
            )
            answer = response.text

            generation_time = time.time() - start_time
            self.logger.info(f"Answer generated via Ollama in {generation_time:.2f}s")

            return answer

        except OllamaClientError as e:
            error_msg = f"Ollama generation error: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"
        except Exception as e:
            error_msg = f"Unexpected error generating answer: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

    async def generate_answer_async(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> str:
        """
        Asynchronous answer generation using Ollama.

        Args:
            prompt: The user prompt / question with context.
            system_prompt: Optional system prompt override.

        Returns:
            Generated answer text.
        """
        if not self.is_initialized():
            error_msg = "OllamaGenerator not initialized"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

        try:
            start_time = time.time()

            if hasattr(self.client, "generate_async"):
                answer = await self.client.generate_async(
                    prompt=prompt,
                    system_prompt=system_prompt,
                )
            else:
                response = self.client.generate(
                    prompt=prompt,
                    config=LLMConfig(
                        model=self.model_name,
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                    ),
                    system_prompt=system_prompt,
                )
                answer = response.text

            generation_time = time.time() - start_time
            self.logger.info(f"Answer generated via Ollama (async) in {generation_time:.2f}s")

            return answer

        except OllamaClientError as e:
            error_msg = f"Ollama generation error: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"
        except Exception as e:
            error_msg = f"Unexpected error generating answer: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the Ollama model.

        Returns:
            Dictionary with model information.
        """
        return {
            "provider": "ollama",
            "model_name": self.model_name,
            "base_url": getattr(self.client, "base_url", None) if self.client else None,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "initialized": self.is_initialized(),
        }


# ──────────────────────────────────────────────────────────
# LegacyGenerator — DialoGPT Fallback
# ──────────────────────────────────────────────────────────


class LegacyGenerator:
    """
    LLM-based answer generator using HuggingFace Transformers (DialoGPT).

    This is the LEGACY fallback generator. Use OllamaGenerator for
    production workloads. This remains for backwards compatibility
    and for environments where Ollama cannot be installed.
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
            "provider": "legacy",
            "model_name": self.model_name,
            "device": self.device,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "initialized": self.is_initialized(),
        }


# Backwards compatibility alias
Generator = LegacyGenerator


# ──────────────────────────────────────────────────────────
# Factory Function
# ──────────────────────────────────────────────────────────


def create_generator(
    config: Dict[str, Any], logger: logging.Logger
) -> "OllamaGenerator | LegacyGenerator":
    """
    Factory function: create the right generator based on config.

    Reads config['llm']['provider'] to decide:
    - "ollama" → OllamaGenerator (recommended)
    - "legacy" or "transformers" → LegacyGenerator (DialoGPT fallback)
    - missing/unknown → tries Ollama first, falls back to Legacy

    Args:
        config: Full ALP configuration dictionary.
        logger: Logger instance.

    Returns:
        An initialized generator (OllamaGenerator or LegacyGenerator).
    """
    llm_config = config.get("llm", {})
    provider = llm_config.get("provider", "").lower()

    if provider == "ollama":
        if not OLLAMA_AVAILABLE:
            logger.warning(
                "Ollama requested but ollama_client module not available. "
                "Falling back to LegacyGenerator."
            )
            return LegacyGenerator(config, logger)
            
        logger.info("Attempting to connect to OllamaGenerator (provider=ollama)")
        gen = OllamaGenerator(config, logger)
        if gen.initialize():
            return gen
            
        logger.warning(
            "Ollama configured but failed to initialize (e.g., model missing or server down). "
            "Gracefully falling back to LegacyGenerator."
        )
        return LegacyGenerator(config, logger)

    elif provider in ("legacy", "transformers", "dialogpt"):
        logger.info(f"Creating LegacyGenerator (provider={provider})")
        return LegacyGenerator(config, logger)

    else:
        # Auto-detect: try Ollama first, fall back to Legacy
        if OLLAMA_AVAILABLE:
            logger.info(
                "No explicit provider set. Trying OllamaGenerator first..."
            )
            gen = OllamaGenerator(config, logger)
            if gen.initialize():
                return gen
            logger.warning(
                "Ollama not available. Falling back to LegacyGenerator."
            )

        logger.info("Creating LegacyGenerator (auto-fallback)")
        return LegacyGenerator(config, logger)
