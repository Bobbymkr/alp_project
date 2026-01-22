#!/usr/bin/env python3
"""
Test script for Auto-Pilot functionality
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.business_logic import ALPBusinessLogic
from src.utils import setup_logging_advanced, load_config


def test_auto_pilot():
    """Test the auto-pilot functionality."""
    print("Testing Auto-Pilot functionality...")

    # Load config
    config = load_config()

    # Setup logging
    logger = setup_logging_advanced(config)

    # Create business logic instance
    business_logic = ALPBusinessLogic(config, logger)

    # Create test ingestion data (simulate successful ingestion)
    test_docs = [
        {
            "doc_name": "test_doc1.pdf",
            "file_path": "data/new_books/test_doc1.pdf",
            "file_hash": "test_hash_1",
            "status": "success",
        },
        {
            "doc_name": "test_doc2.pdf",
            "file_path": "data/new_books/test_doc2.pdf",
            "file_hash": "test_hash_2",
            "status": "success",
        },
        {
            "doc_name": "failed_doc.pdf",
            "file_path": "data/new_books/failed_doc.pdf",
            "status": "failed",
            "error_message": "File not found",
        },
    ]

    print("Running auto-pilot on test data...")
    result = business_logic.auto_pilot_ingestion(test_docs)

    print("Auto-pilot test completed!")
    print(f"Result: {result}")

    # Check if status file was created
    if os.path.exists("logs/auto_pilot_status.json"):
        print("Status file created successfully")
        with open("logs/auto_pilot_status.json", "r") as f:
            import json

            status_data = json.load(f)
            print(f"Status data: {status_data}")
    else:
        print("Status file was not created")


if __name__ == "__main__":
    test_auto_pilot()
