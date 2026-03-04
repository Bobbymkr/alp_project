#!/usr/bin/env python3
"""
Test script to verify CourseLoader ingestion (YouTube/Coursera/ZIP).
"""
import sys
import os
import argparse
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.utils import load_config, setup_logging_advanced
from src.business_logic import ALPBusinessLogic

class MockCLI:
    def __init__(self, source_type, source_url, course_name):
        self.source_type = source_type
        self.source_url = source_url
        self.course_name = course_name
        self.prompts = [
            "1", # Select source type (1 for YouTube)
            self.source_url,
            self.course_name
        ]
        self.prompt_idx = 0

    def display_error(self, msg):
        print(f"[ERROR] {msg}")

    def display_info(self, msg):
        print(f"[INFO] {msg}")

    def display_success(self, msg):
        print(f"[SUCCESS] {msg}")

    def prompt_continue(self):
        print("[CONTINUE]")

# Mock builtin input globally just for this test script hack
import builtins
original_input = builtins.input

def mock_input(prompt=""):
    print(prompt, end="")
    global mock_cli_instance
    val = mock_cli_instance.prompts[mock_cli_instance.prompt_idx]
    mock_cli_instance.prompt_idx += 1
    print(val)
    return val
    
builtins.input = mock_input
mock_cli_instance = None


def main():
    parser = argparse.ArgumentParser(description="Test Course Ingestion")
    parser.add_argument("--url", required=True, help="YouTube URL to ingest")
    parser.add_argument("--name", default="Test Course", help="Name of the course")
    args = parser.parse_args()

    config = load_config()
    logger = setup_logging_advanced(config)

    logic = ALPBusinessLogic(config, logger)
    
    global mock_cli_instance
    mock_cli_instance = MockCLI("youtube", args.url, args.name)
    
    print(f"Starting test ingestion for {args.url} as '{args.name}'")
    logic.ingest_course(mock_cli_instance)
    
if __name__ == "__main__":
    main()
