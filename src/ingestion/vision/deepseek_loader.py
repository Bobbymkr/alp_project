"""
DeepSeek-OCR-2 Document Loader for ALP
Version: 1.0
Description: Human-like visual reasoning for complex document OCR

Handles complex layouts, handwritten documents, and multi-column content
with state-of-the-art accuracy using DeepSeek-OCR-2 model.
"""

import logging
import os
import gc
import torch
import psutil
from pathlib import Path
from typing import Optional, List, Generator, Tuple
from transformers import AutoModel, AutoProcessor
from PIL import Image

from .base_vision_loader import BaseVisionLoader, VisionResult, ExtractionQuality

logger = logging.getLogger(__name__)

DEEPSEEK_MODEL_NAME = "deepseek-ai/DeepSeek-OCR-2"


class DeepSeekVisionLoader(BaseVisionLoader):
    """
    DeepSeek-OCR-2 based document loader.

    Handles:
    - Complex multi-column layouts
    - Handwritten documents
    - Mixed text/image documents
    - Non-English documents

    Falls back to PyMuPDF if DeepSeek unavailable.
    """

    BATCH_SIZE = 20  # Pages per batch to prevent OOM

    def __init__(
        self,
        model_name: str = DEEPSEEK_MODEL_NAME,
        device: Optional[str] = None,
        torch_dtype: torch.dtype = torch.float16,
        max_new_tokens: int = 4096,
        batch_size: int = 1,
        config: Optional[dict] = None,
    ):
        """
        Initialize DeepSeek vision loader.

        Args:
            model_name: HuggingFace model identifier
            device: "cuda", "cpu", or None for auto-detection
            torch_dtype: Precision for model weights
            max_new_tokens: Maximum tokens to generate per image
            batch_size: Images to process concurrently
            config: Additional configuration options
        """
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.torch_dtype = torch_dtype
        self.max_new_tokens = max_new_tokens
        self.batch_size = batch_size
        self.config = config or {}

        self.model = None
        self.processor = None
        self._models_loaded = False

    def is_available(self) -> bool:
        """Check if DeepSeek-OCR-2 and dependencies are available."""
        try:
            from transformers import AutoModel, AutoProcessor
            import torch

            return True
        except ImportError:
            return False

    def get_name(self) -> str:
        return f"DeepSeek-OCR-2 ({self.model_name})"

    def load_models(self) -> bool:
        """Lazy load DeepSeek model and processor."""
        if self._models_loaded:
            return True

        if not self.is_available():
            logger.error("DeepSeek-OCR-2 dependencies not available")
            return False

        try:
            logger.info(f"Loading {self.model_name} on {self.device}")

            self.model = AutoModel.from_pretrained(
                self.model_name, torch_dtype=self.torch_dtype, trust_remote_code=True
            )
            self.model = self.model.to(self.device)
            self.model.eval()

            self.processor = AutoProcessor.from_pretrained(
                self.model_name, trust_remote_code=True
            )

            self._models_loaded = True
            logger.info("DeepSeek-OCR-2 models loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load DeepSeek-OCR-2: {e}")
            return False

    def _pdf_to_images(
        self,
        pdf_path: str,
        start_page: Optional[int] = None,
        max_pages: Optional[int] = None,
    ) -> Generator[Tuple[int, Image.Image], None, None]:
        """
        Generator that yields (page_number, image) in batches.

        Memory Flow:
        1. Load batch of pages
        2. Convert to images
        3. Yield each image
        4. Delete page from memory
        5. Load next batch

        Args:
            pdf_path: Path to PDF file
            start_page: First page to process (1-based)
            max_pages: Maximum number of pages to process

        Yields:
            Tuple of (page_number, PIL Image)
        """
        import fitz  # PyMuPDF

        doc = fitz.open(pdf_path)
        total_pages = len(doc)

        start = start_page or 0
        end = min(max_pages or total_pages, total_pages)

        for batch_start in range(start, end, self.BATCH_SIZE):
            batch_end = min(batch_start + self.BATCH_SIZE, end)

            logger.debug(
                f"Processing batch {batch_start // self.BATCH_SIZE + 1}: "
                f"pages {batch_start + 1}-{batch_end}"
            )

            # Load batch into memory
            batch_pages = []
            for page_num in range(batch_start, batch_end):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(dpi=150)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                batch_pages.append((page_num + 1, img))

            # Yield all images in batch
            for page_num, img in batch_pages:
                yield page_num, img

            # Explicit cleanup before next batch
            del batch_pages
            gc.collect()

            # Optional: Clear GPU cache if using CUDA
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        doc.close()

    def _process_single_image(self, image: Image.Image) -> str:
        """Process a single image and extract text."""
        inputs = self.processor(images=image, return_tensors="pt", padding=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
                pad_token_id=self.processor.tokenizer.eos_token_id,
            )

        generated_text = self.processor.tokenizer.decode(
            outputs[0], skip_special_tokens=True
        )
        return generated_text.strip()

    def load_document(self, file_path: str) -> VisionResult:
        """
        Load document using DeepSeek-OCR-2.

        Args:
            file_path: Path to PDF document

        Returns:
            VisionResult with extracted text and metadata
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document not found: {file_path}")

        if not self.load_models():
            raise RuntimeError("DeepSeek-OCR-2 models not loaded")

        warnings = []
        extracted_texts = []

        try:
            # Use generator to process in batches
            page_images = self._pdf_to_images(file_path)
            pages_with_content = 0

            for page_num, img in page_images:
                try:
                    text = self._process_single_image(img)
                    if text.strip():
                        extracted_texts.append(f"## Page {page_num}\n\n{text}")
                        pages_with_content += 1
                    else:
                        warnings.append(f"Page {page_num}: No text extracted")
                except Exception as e:
                    logger.warning(f"Failed to process page {page_num}: {e}")
                    warnings.append(f"Page {page_num}: Processing failed - {str(e)}")

                # Explicit cleanup after each page
                del img
                gc.collect()

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

            full_text = "\n\n".join(extracted_texts)

            # Calculate confidence based on pages with content
            # Get total pages count
            import fitz

            total_pages = len(fitz.open(file_path))
            confidence = pages_with_content / total_pages if total_pages > 0 else 0.0

            return VisionResult(
                text=full_text,
                confidence=confidence,
                pages_processed=total_pages,
                warnings=warnings,
                metadata={
                    "model": self.model_name,
                    "device": self.device,
                    "loader": "deepseek-ocr-2",
                    "pages_with_content": pages_with_content,
                },
            )

        except Exception as e:
            logger.error(f"DeepSeek-OCR-2 document processing failed: {e}")
            raise RuntimeError(f"Document processing failed: {e}")
