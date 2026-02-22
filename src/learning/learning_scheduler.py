"""
Autonomous Learning Scheduler for ALP.

Runs a background file watcher that detects when new source documents
are dropped into the `data/new_books` directory. It deduplicates them against
known sources and triggers the LangGraph Agent learning loop.

Author: Marcus (Knowledge Systems Engineer)
Phase: 7 — User Interaction & Continuous Learning
"""

import logging
import os
import time
from typing import Any, Dict

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Simulated import of the actual LangGraph agent runner
# from src.learning.agent_graph import LearningAgent


class DocumentDropHandler(FileSystemEventHandler):
    """Watches the target directory for new PDF/TXT files."""
    
    def __init__(self, scheduler: 'LearningScheduler'):
        self.scheduler = scheduler
        super().__init__()
        
    def on_created(self, event):
        if event.is_directory:
            return
            
        filepath = event.src_path
        if filepath.lower().endswith(('.pdf', '.txt', '.md')):
            self.scheduler.logger.info(f"New document detected: {filepath}")
            self.scheduler.queue_document(filepath)


class LearningScheduler:
    """Orchestrates the continuous ingestion of new knowledge."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.observer = None
        self.watch_dir = self.config.get("scheduler", {}).get("watch_dir", "./data/new_books")
        
        # Ensure watch dir exists
        os.makedirs(self.watch_dir, exist_ok=True)
        
        # In a real setup, we would initialize the LangGraph agent here
        # self.agent = LearningAgent(config, logger)

    def start_watching(self):
        """Start the watchdog observer."""
        if self.observer:
            self.logger.warning("Scheduler is already running.")
            return
            
        self.logger.info(f"Starting Learning Scheduler. Watching directory: {self.watch_dir}")
        self.observer = Observer()
        event_handler = DocumentDropHandler(self)
        
        self.observer.schedule(event_handler, self.watch_dir, recursive=False)
        self.observer.start()

    def stop_watching(self):
        """Stop the background watcher."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            self.logger.info("Learning Scheduler stopped.")

    def queue_document(self, filepath: str):
        """
        Validate, deduplicate, and trigger the agent loop.
        """
        try:
            # 1. Wait a moment for the file copy to finish
            time.sleep(1)
            
            # 2. Check if file is still there and readable
            if not os.path.exists(filepath):
                return
                
            file_size = os.path.getsize(filepath)
            if file_size == 0:
                self.logger.warning(f"File {filepath} is empty. Skipping.")
                return
                
            # 3. Deduplication Check
            # We mock looking up the source by a hash of its content
            is_duplicate = self._check_duplicate(filepath)
            if is_duplicate:
                self.logger.info(f"Document {filepath} is already ingested. Skipping.")
                return
                
            self.logger.info(f"Document {filepath} queued for learning stream.")
            
            # 4. Trigger LangGraph via memory or event pub/sub
            # We simulate the trigger for Phase 7
            self._trigger_agent_loop(filepath)
            
        except Exception as e:
            self.logger.error(f"Error processing dropped document {filepath}: {e}")

    def _check_duplicate(self, filepath: str) -> bool:
        """Simulate checking source_manager for existing document hashes."""
        return False

    def _trigger_agent_loop(self, filepath: str):
        """Simulate the kickoff of the agent_graph extraction phase."""
        self.logger.info(f"Triggering LangGraph agent for {filepath}")
        # agent.run(filepath)
