"""
Embedding Generator Module for ALP

Extracted from src/ingest.py for modular architecture.
Handles text-to-vector embedding generation.

This module provides:
- Embedding model initialization (CPU/GPU)
- Batch embedding generation
- Model information retrieval

Dependencies:
- sentence-transformers for embeddings
- PyTorch for GPU support
"""

import logging
from typing import Any, Dict, List, Optional

__all__ = ["EmbeddingGenerator", "create_embedding_generator", "SentenceTransformer"]

# sentence-transformers for embeddings
try:
    from sentence_transformers import SentenceTransformer

    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError as e:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logging.warning(
        f"sentence-transformers not available: {e}. Embedding generation will not work."
    )
    SentenceTransformer = None

# tqdm for progress tracking
try:
    from tqdm import tqdm

    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False
    logging.warning("tqdm not available. Progress bars will not be shown.")

    def tqdm(iterable=None, **kwargs) -> Any:
        return iterable if iterable else range(0)


class EmbeddingGenerator:
    """
    Converts text chunks into mathematical representations (vectors).

    Why do we need this? Computers can't understand text directly. We need
    to convert text into numbers (vectors) so the computer can:
    - Compare similarity between texts
    - Search for relevant information quickly
    - Store knowledge efficiently

    Think of it like creating a "fingerprint" for each piece of text.
    Similar texts have similar fingerprints.

    Model used: sentence-transformers/all-MiniLM-L6-v2
    - This is different from the chat model (TinyLlama/Llama3)
    - This model is specifically for creating embeddings
    - It's fast and works well for search

    Supports both CPU and GPU:
    - GPU: Fast processing (seconds)
    - CPU: Slower but works on any computer (minutes)

    Responsibilities:
    - Load the embedding model when needed
    - Convert text chunks into vectors (embeddings)
    - Process multiple chunks efficiently (batching)
    - Handle errors gracefully (GPU fallback to CPU)

    Example:
        >>> generator = EmbeddingGenerator(config, logger)
        >>> embeddings = generator.generate_embeddings(chunks)
        >>> print(f"Generated {len(embeddings)} embeddings")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize embedding generator.

        Args:
            config: Configuration dictionary
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger
        self.model = None
        self.ollama_client = None

        emb_config = config.get("embeddings", {})
        self.provider = emb_config.get("provider", "sentence-transformers").lower()

        model_config = config.get("model", {})
        
        if self.provider == "ollama":
            self.model_name = emb_config.get("model_name", "nomic-embed-text")
            self.device = "ollama"
            try:
                from src.chat.ollama_client import OllamaClient
                self.ollama_client = OllamaClient.from_config(self.config)
            except ImportError:
                self.logger.warning("OllamaClient not available, falling back to local transformers.")
                self.provider = "sentence-transformers"
        
        if self.provider != "ollama":
            self.model_name = model_config.get(
                "embedding_model_name", "sentence-transformers/all-MiniLM-L6-v2"
            )
            self.device = model_config.get("embedding_device", "cuda")

        # Performance settings
        perf_config = config.get("performance", {})
        self.batch_size = perf_config.get("batch_size", 32)

    def initialize_model(self, warmup: bool = True) -> None:
        """
        Lazy load the embedding model.

        Falls back to CPU if GPU unavailable.
        Only loads when first needed.

        Implements fail-soft: logs errors but doesn't crash.

        Args:
            warmup: If True, warm up model with test encoding
        """
        if self.provider == "ollama" and self.ollama_client:
            if getattr(self, "_ollama_ready", False):
                return
            mode = "CLOUD (Auth)" if self.ollama_client.api_key else "LOCAL (No Auth)"
            self.logger.info(f"Checking {mode} Ollama embedding endpoint for {self.model_name}...")
            
            if self.ollama_client.health_check():
                if self.ollama_client.is_model_available(self.model_name):
                    self.logger.info(f"Ollama {mode} embedding model {self.model_name} initialized")
                    self._ollama_ready = True
                    return
                else:
                    self.logger.warning(f"Ollama API is healthy, but model '{self.model_name}' is missing. Falling back to local SentenceTransformers.")
                    self.provider = "sentence-transformers"
                    self.model_name = self.config.get("model", {}).get(
                        "embedding_model_name", "sentence-transformers/all-MiniLM-L6-v2"
                    )
                    self.device = self.config.get("model", {}).get("embedding_device", "cuda")
            else:
                self.logger.warning("Ollama API unreachable. Falling back to local SentenceTransformers.")
                self.provider = "sentence-transformers"
                self.model_name = self.config.get("model", {}).get(
                    "embedding_model_name", "sentence-transformers/all-MiniLM-L6-v2"
                )
                self.device = self.config.get("model", {}).get("embedding_device", "cuda")

        if self.model is not None:
            # Model already loaded
            return

        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            error_msg = "sentence-transformers not available. Cannot initialize model."
            self.logger.error(error_msg)
            raise ImportError(error_msg)

        try:
            # Determine device (with fallback)
            target_device = self.device

            # Check if CUDA is available if device is 'cuda'
            if target_device == "cuda":
                try:
                    import torch

                    if not torch.cuda.is_available():
                        self.logger.warning(
                            "CUDA requested but not available. Falling back to CPU."
                        )
                        target_device = "cpu"
                except ImportError:
                    self.logger.warning("PyTorch not available. Using CPU.")
                    target_device = "cpu"

            # Load model
            self.logger.info(
                f"Loading embedding model: {self.model_name} on {target_device}"
            )
            self.model = SentenceTransformer(self.model_name, device=target_device)

            # Warm up model to avoid cold start
            if warmup:
                self.logger.debug("Warming up embedding model")
                try:
                    self.model.encode(["test"], show_progress_bar=False)
                except Exception as warmup_error:
                    self.logger.warning(f"Model warmup failed: {warmup_error}")

            # Update device if it was changed
            if target_device != self.device:
                self.device = target_device
                self.logger.info(
                    f"Model loaded on {target_device} (fallback from {self.device})"
                )
            else:
                self.logger.info(f"Model loaded successfully on {target_device}")

        except Exception as e:
            # Try CPU fallback if GPU failed
            if self.device == "cuda":
                self.logger.warning(
                    f"GPU loading failed: {e}. Attempting CPU fallback..."
                )
                try:
                    self.device = "cpu"
                    self.model = SentenceTransformer(self.model_name, device="cpu")
                    if warmup:
                        try:
                            self.model.encode(["test"], show_progress_bar=False)
                        except Exception as warmup_error:
                            self.logger.warning(f"Model warmup failed: {warmup_error}")
                    self.logger.info("Model loaded successfully on CPU (fallback)")
                except Exception as cpu_error:
                    error_msg = f"Failed to load model on both GPU and CPU: {cpu_error}"
                    self.logger.error(error_msg)
                    raise RuntimeError(error_msg) from cpu_error
            else:
                error_msg = f"Failed to load embedding model: {e}"
                self.logger.error(error_msg)
                raise RuntimeError(error_msg) from e

    def generate_embeddings(self, chunks: List[Any]) -> List[List[float]]:
        """
        Generate embeddings for chunks.

        Uses batch processing for efficiency.
        Shows progress with tqdm.

        Implements fail-soft: returns empty list on error instead of crashing.

        Args:
            chunks: List of Document chunks to embed

        Returns:
            List of embedding vectors (one per chunk)
        """
        if not chunks:
            self.logger.warning("No chunks provided for embedding generation")
            return []

        # Initialize model if not already loaded
        try:
            self.initialize_model()
        except Exception as e:
            error_msg = f"Cannot initialize model for embedding generation: {e}"
            self.logger.error(error_msg)
            return []

        try:
            # Extract text from chunks
            texts = [chunk.page_content for chunk in chunks]

            if self.provider == "ollama" and getattr(self, "_ollama_ready", False):
                self.logger.info(f"Generating {len(texts)} embeddings via Ollama ({self.model_name})")
                embeddings = self.ollama_client.embed(texts, model=self.model_name)
                return embeddings

            # Generate embeddings with batch processing and progress tracking
            if TQDM_AVAILABLE:
                # Show progress bar
                embeddings = []

                with tqdm(
                    total=len(texts), desc="Generating embeddings", unit="chunk"
                ) as pbar:
                    for i in range(0, len(texts), self.batch_size):
                        batch_texts = texts[i : i + self.batch_size]
                        batch_embeddings = self.model.encode(
                            batch_texts,
                            batch_size=len(batch_texts),
                            show_progress_bar=False,
                            normalize_embeddings=True,
                        )
                        embeddings.extend(batch_embeddings.tolist())
                        pbar.update(len(batch_texts))
            else:
                # No progress bar
                embeddings = self.model.encode(
                    texts,
                    batch_size=self.batch_size,
                    show_progress_bar=False,
                    normalize_embeddings=True,
                ).tolist()

            self.logger.info(
                f"Generated {len(embeddings)} embeddings (device: {self.device})"
            )
            return embeddings

        except Exception as e:
            error_msg = f"Error generating embeddings: {str(e)}"
            self.logger.error(error_msg)

            # Try CPU fallback if GPU error
            if self.device == "cuda" and (
                "cuda" in str(e).lower() or "gpu" in str(e).lower()
            ):
                self.logger.warning("GPU error detected. Attempting CPU fallback...")
                try:
                    # Reinitialize on CPU
                    self.model = None
                    self.device = "cpu"
                    self.initialize_model()

                    # Retry on CPU
                    texts = [chunk.page_content for chunk in chunks]
                    embeddings = self.model.encode(
                        texts,
                        batch_size=self.batch_size,
                        show_progress_bar=False,
                        normalize_embeddings=True,
                    ).tolist()

                    self.logger.info(
                        f"Generated {len(embeddings)} embeddings on CPU (fallback)"
                    )
                    return embeddings
                except Exception as fallback_error:
                    error_msg = f"CPU fallback also failed: {fallback_error}"
                    self.logger.error(error_msg)
                    return []

            return []

    def batch_process(self, chunks: List[Any], batch_size: int) -> List[List[float]]:
        """
        Process chunks in batches.

        Args:
            chunks: List of Document chunks to process
            batch_size: Number of chunks per batch

        Returns:
            List of embedding vectors
        """
        if not chunks:
            return []

        # Initialize model if needed
        if self.model is None:
            try:
                self.initialize_model()
            except Exception as e:
                self.logger.error(f"Cannot initialize model: {e}")
                return []

        try:
            texts = [chunk.page_content for chunk in chunks]
            
            if self.provider == "ollama" and getattr(self, "_ollama_ready", False):
                return self.ollama_client.embed(texts, model=self.model_name)

            embeddings = []

            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i : i + batch_size]
                batch_embeddings = self.model.encode(
                    batch_texts,
                    batch_size=len(batch_texts),
                    show_progress_bar=False,
                    normalize_embeddings=True,
                )
                embeddings.extend(batch_embeddings.tolist())

            return embeddings

        except Exception as e:
            error_msg = f"Error in batch processing: {str(e)}"
            self.logger.error(error_msg)
            return []

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get model information for logging.

        Returns:
            Dictionary with model details:
            - model_name: Name of the model
            - device: Device being used (cuda/cpu)
            - batch_size: Batch size for processing
            - is_loaded: Whether model is loaded
            - embedding_dimension: Dimension of embeddings (if model loaded)
        """
        info = {
            "model_name": self.model_name,
            "device": self.device,
            "batch_size": self.batch_size,
            "is_loaded": self.model is not None,
        }

        if self.model is not None:
            try:
                # Get embedding dimension by encoding a test string
                test_embedding = self.model.encode(["test"], show_progress_bar=False)
                info["embedding_dimension"] = len(test_embedding[0])
            except Exception:
                info["embedding_dimension"] = None

        return info


def create_embedding_generator(
    config: Dict[str, Any], logger: logging.Logger
) -> EmbeddingGenerator:
    """
    Factory function to create EmbeddingGenerator instance.

    Args:
        config: Configuration dictionary
        logger: Logger instance

    Returns:
        EmbeddingGenerator instance
    """
    return EmbeddingGenerator(config, logger)
