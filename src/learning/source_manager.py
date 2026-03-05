"""
Source Manager for ALP.

Tracks the metadata, versions, and duplicate status of source documents
(PDFs, TXT) ingested by the system.

Author: Marcus (Knowledge Systems Engineer)
Phase: 7 — User Interaction & Continuous Learning
"""

import hashlib
import logging
import os
import sqlite3
from typing import Any, Dict, Optional


class SourceManager:
    """Manages the lifecycle and deduplication of source files."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        data_dir = self.config.get("database", {}).get("persist_directory", "./data")
        os.makedirs(data_dir, exist_ok=True)
        self.db_path = os.path.join(data_dir, "sources.db")
        
        self._init_db()

    def _init_db(self):
        """Create tables if they don't exist."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sources (
                        id TEXT PRIMARY KEY,
                        filename TEXT NOT NULL,
                        file_hash TEXT NOT NULL UNIQUE,
                        version INTEGER DEFAULT 1,
                        ingested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        domain TEXT DEFAULT 'global'
                    )
                ''')
                # Add collection_id column safely
                try:
                    cursor.execute("ALTER TABLE sources ADD COLUMN collection_id TEXT")
                except sqlite3.OperationalError:
                    pass
                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to initialize Sources DB: {e}")

    def track_source(self, filepath: str, domain: str = "global", collection_id: Optional[str] = None) -> bool:
        """
        Hash the file to check for duplicates. If new, log it.
        Returns True if the file should be processed, False if duplicate.
        """
        if not os.path.exists(filepath):
            self.logger.error(f"File not found: {filepath}")
            return False
            
        file_hash = self._calculate_hash(filepath)
        filename = os.path.basename(filepath)
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check for exact duplicate via hash
                cursor.execute("SELECT id, filename FROM sources WHERE file_hash = ?", (file_hash,))
                existing_hash = cursor.fetchone()
                
                if existing_hash:
                    self.logger.info(f"Duplicate content detected: {filename} matches {existing_hash[1]}")
                    return False
                    
                # Check for version update (same filename, different hash)
                cursor.execute("SELECT version FROM sources WHERE filename = ? ORDER BY version DESC LIMIT 1", (filename,))
                existing_name = cursor.fetchone()
                
                version = 1
                if existing_name:
                    version = existing_name[0] + 1
                    self.logger.info(f"New version detected for {filename}. Upgrading to v{version}")
                    
                # Store new source record
                source_id = f"{filename}_v{version}_{file_hash[:8]}"
                cursor.execute(
                    "INSERT INTO sources (id, filename, file_hash, version, domain, collection_id) VALUES (?, ?, ?, ?, ?, ?)",
                    (source_id, filename, file_hash, version, domain, collection_id)
                )
                conn.commit()
                return True
                
        except sqlite3.Error as e:
            self.logger.error(f"Database error tracking source {filepath}: {e}")
            return False

    def _calculate_hash(self, filepath: str) -> str:
        """Calculate SHA-256 hash of a file."""
        hasher = hashlib.sha256()
        with open(filepath, 'rb') as afile:
            buf = afile.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = afile.read(65536)
        return hasher.hexdigest()
