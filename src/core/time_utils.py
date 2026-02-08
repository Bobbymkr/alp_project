"""
Time and Device Utilities Module for ALP

Provides timestamp formatting and device detection.
"""

import logging
from datetime import datetime
from typing import Optional, Tuple


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Convert a datetime into a readable string format.

    Args:
        dt: Datetime object (uses current time if None)

    Returns:
        Formatted timestamp string: YYYY-MM-DD HH:MM:SS
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def get_device_and_model() -> Tuple[str, str]:
    """
    Auto-detect device (CPU/GPU) and select appropriate model.

    Returns:
        Tuple[str, str]: (device, model_name)
        - device: "cuda" or "cpu"
        - model_name: Full HuggingFace model identifier
    """
    try:
        import torch

        if torch.cuda.is_available():
            device = "cuda"
            model_name = "meta-llama/Meta-Llama-3-8B-Instruct"
            logging.getLogger("ALP").info(f"NVIDIA GPU detected - Using {model_name}")
            print(f"[PASS] NVIDIA GPU Detected - Using Device: {device}")
            print(f"[PASS] Model: {model_name} (Fast Mode - College A100)")
            return device, model_name

        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").info(f"CPU mode - Using {model_name}")
        print(f"[PASS] CPU Mode - Using Device: {device}")
        print(f"[PASS] Model: {model_name} (Laptop-Friendly Mode)")
        print("[WARN] Note: CPU processing will be slower (30-60 seconds per answer)")

        return device, model_name

    except ImportError:
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").warning(
            "PyTorch not available - defaulting to CPU mode"
        )
        print(f"[WARN] PyTorch not detected - Using Device: {device}")
        print(f"[PASS] Model: {model_name}")
        return device, model_name

    except Exception as e:
        device = "cpu"
        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        logging.getLogger("ALP").error(
            f"Error detecting device: {e} - defaulting to CPU"
        )
        print(f"[WARN] Error detecting GPU - Using Device: {device}")
        print(f"[PASS] Model: {model_name}")
        return device, model_name
