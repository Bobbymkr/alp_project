"""
User Interaction Tracker for ALP.

Tracks user queries, interactions, and topics of interest in a local
SQLite database to guide autonomous learning priorities.

Author: Marcus (Knowledge Systems Engineer)
Phase: 7 — User Interaction & Continuous Learning
"""

import logging
import sqlite3
import os
from datetime import datetime
from typing import Any, Dict, List, Optional


class UserInteractionTracker:
    """Manages the lifecycle of user query telemetry."""

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        
        # Setup SQLite Database path
        data_dir = self.config.get("database", {}).get("persist_directory", "./data")
        os.makedirs(data_dir, exist_ok=True)
        self.db_path = os.path.join(data_dir, "interactions.db")
        
        self._init_db()

    def _init_db(self):
        """Create tables if they don't exist."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS queries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        query_text TEXT NOT NULL,
                        mapped_topic TEXT,
                        domain_filter TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        success BOOLEAN
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            self.logger.error(f"Failed to initialize Interaction DB: {e}")

    def record_query(self, query: str, topic: Optional[str] = None, domain: Optional[str] = None, success: bool = True):
        """Log a user query to the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # Basic heuristic extraction if no topic provided
                if not topic:
                    topic = self._extract_topic_heuristic(query)
                    
                cursor.execute(
                    "INSERT INTO queries (query_text, mapped_topic, domain_filter, success) VALUES (?, ?, ?, ?)",
                    (query, topic, domain or "global", success)
                )
                conn.commit()
                self.logger.debug(f"Recorded query for topic: {topic}")
        except sqlite3.Error as e:
            self.logger.error(f"Error recording query: {e}")

    def get_topic_frequency(self, days_lookback: int = 7) -> List[Dict[str, Any]]:
        """Return the most frequently queried topics to guide autonomous learning."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(f'''
                    SELECT mapped_topic, COUNT(*) as frequency 
                    FROM queries 
                    WHERE timestamp >= datetime('now', '-{days_lookback} days')
                    AND mapped_topic != 'unknown'
                    GROUP BY mapped_topic 
                    ORDER BY frequency DESC 
                    LIMIT 20
                ''')
                
                return [{"topic": row["mapped_topic"], "count": row["frequency"]} for row in cursor.fetchall()]
        except sqlite3.Error as e:
            self.logger.error(f"Error fetching topic frequency: {e}")
            return []

    def get_priority_topics(self) -> List[str]:
        """Get top topics that need attention (e.g. for the Agent Loop)."""
        freqs = self.get_topic_frequency()
        return [f["topic"] for f in freqs if f["count"] >= 3]

    def _extract_topic_heuristic(self, text: str) -> str:
        """Primitive keyword extraction. In production, connect to LLM."""
        words = text.lower().replace("?", "").replace(".", "").split()
        stop_words = {"what", "is", "the", "how", "why", "who", "when", "tell", "me", "about"}
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        if keywords:
            return keywords[-1] # Grabbing the last substantial word as a primitive guess
        return "unknown"
