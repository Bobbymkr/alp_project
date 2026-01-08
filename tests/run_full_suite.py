"""
Week 8: Comprehensive Test Suite for ALP
Version: 1.0
Description: Automated testing for Ingestion, Audit, and Chat functionality
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Unbiased Testing

This test suite verifies:
1. Ingestion: PDFs are processed and stored in ChromaDB
2. Audit: Consistency checks generate valid scores
3. Chat: RAG pipeline retrieves and answers questions

VULNERABILITY MITIGATIONS:
- Clean State: Deletes ChromaDB before tests
- Specific Assertions: Checks for exact keywords, not generic responses
- Error Handling: All tests wrapped in try-except
- Timeouts: 60-second timeout for LLM generation
- False Positive Prevention: Verifies actual content, not just "success" messages
"""

import os
import sys
import time
import shutil
from datetime import datetime
from typing import Dict, Any, Tuple

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils import load_config, setup_logging_advanced, calculate_file_hash
from src.ingest import IngestionOrchestrator
from src.chat import create_chat_engine


class TestSuite:
    """
    Comprehensive test suite for ALP system.

    Tests are run in sequence:
    1. Clean environment (delete old database)
    2. Test ingestion (process PDFs)
    3. Test audit (verify consistency)
    4. Test chat (verify RAG pipeline)
    """

    def __init__(self):
        """Initialize test suite."""
        self.config = None
        self.logger = None
        self.test_results = []
        self.start_time = None
        self.test_documents_dir = "tests/test_documents"
        self.chroma_db_dir = "data/chroma_db"
        self.audit_report_file = "logs/audit_report.txt"

    def setup(self) -> bool:
        """
        Set up test environment.

        Returns:
            True if setup successful, False otherwise
        """
        try:
            print("=" * 70)
            print("WEEK 8: ALP TEST SUITE")
            print("=" * 70)
            print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()

            self.start_time = time.time()

            # Load configuration
            self.config = load_config()
            self.logger = setup_logging_advanced(self.config)

            self.logger.info("=" * 70)
            self.logger.info("TEST SUITE STARTED")
            self.logger.info("=" * 70)

            return True

        except Exception as e:
            print(f"✗ Setup failed: {e}")
            return False

    def clean_environment(self) -> bool:
        """
        Clean test environment (VULNERABILITY CHECK 1: Clean State).

        Deletes ChromaDB to ensure tests run on fresh data.

        Returns:
            True if cleaning successful, False otherwise
        """
        try:
            print("\n" + "-" * 70)
            print("STEP 0: CLEANING ENVIRONMENT")
            print("-" * 70)

            # Delete ChromaDB directory if it exists
            if os.path.exists(self.chroma_db_dir):
                print(f"⏳ Deleting existing database: {self.chroma_db_dir}")
                shutil.rmtree(self.chroma_db_dir)
                print(f"✓ Database deleted")
                self.logger.info(f"Deleted existing ChromaDB: {self.chroma_db_dir}")
            else:
                print(f"✓ No existing database found (clean state)")
