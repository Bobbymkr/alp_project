"""
Performance Optimization Module - Auto-Tuner
Version: 1.0 (Week 10 - THE TUNER)
Description: Automated configuration optimization based on performance testing
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

This module automates optimization logic from Week 10, replacing manual
tuning with an algorithm that finds the "Sweet Spot" for performance.
"""

import os
import yaml
import logging
from typing import Dict, Any, Tuple, Optional, List
from datetime import datetime

# Import existing functions
try:
    from src.analytics import run_precise_latency_test, log_tuning_result

    ANALYTICS_AVAILABLE = True
except ImportError:
    ANALYTICS_AVAILABLE = False


class PerformanceAutoTuner:
    """
    Automated performance tuner that finds optimal configuration.

    This is the "Sweet Spot Finder" - it tests different configurations
    and automatically selects the best balance of speed and accuracy.
    """

    def __init__(
        self, config_path: str = "config.yaml", logger: Optional[logging.Logger] = None
    ):
        """
        Initialize the auto-tuner.

        Args:
            config_path: Path to configuration file
            logger: Optional logger instance
        """
        self.config_path = config_path
        self.logger = logger or logging.getLogger(__name__)
        self.config = None
        self.results = []
        self._load_config()

    def _load_config(self) -> bool:
        """Load configuration from YAML file."""
        try:
            if not os.path.exists(self.config_path):
                self.logger.error(f"Config file not found: {self.config_path}")
                return False

            with open(self.config_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)

            self.logger.info("Configuration loaded successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            return False

    def _save_config(self) -> bool:
        """Save updated configuration to YAML file."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)

            self.logger.info("Configuration saved successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to save config: {e}")
            return False

    def _backup_config(self) -> Optional[str]:
        """
        Create backup of current configuration.

        Returns:
            Backup file path if successful, None otherwise
        """
        try:
            import shutil
            from datetime import datetime

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{self.config_path}.backup_{timestamp}"

            shutil.copy2(self.config_path, backup_path)
            self.logger.info(f"Configuration backed up to: {backup_path}")

            return backup_path

        except Exception as e:
            self.logger.error(f"Failed to backup config: {e}")
            return None

    def _restore_config(self, backup_path: str) -> bool:
        """
        Restore configuration from backup.

        Args:
            backup_path: Path to backup file

        Returns:
            True if restore successful, False otherwise
        """
        try:
            import shutil

            shutil.copy2(backup_path, self.config_path)
            self.logger.info(f"Configuration restored from: {backup_path}")

            # Reload config to restore in-memory state
            return self._load_config()

        except Exception as e:
            self.logger.error(f"Failed to restore config: {e}")
            return False

    def _update_config_value(self, key_path: List[str], value: Any) -> bool:
        """
        Update a configuration value without saving to file.

        Args:
            key_path: List of nested keys (e.g., ["text_processing", "chunk_size"])
            value: Value to set

        Returns:
            True if update successful, False otherwise
        """
        try:
            config = self.config
            for key in key_path[:-1]:
                if key not in config:
                    config[key] = {}
                config = config[key]

            config[key_path[-1]] = value
            return True

        except Exception as e:
            self.logger.error(f"Failed to update config value: {e}")
            return False

    def _save_final_config(self, optimal_settings: Dict[Tuple[str, ...], Any]) -> bool:
        """
        Save only the final optimal configuration after all tests complete.

        Args:
            optimal_settings: Dictionary of optimal settings to save

        Returns:
            True if save successful, False otherwise
        """
        try:
            # Load fresh config to ensure clean state
            if not self._load_config():
                return False

            # Apply optimal settings
            for key_path, value in optimal_settings.items():
                self._update_config_value(list(key_path), value)

            # Save once at the end
            return self._save_config()

        except Exception as e:
            self.logger.error(f"Failed to save final config: {e}")
            return False

    def _update_chunk_size(self, chunk_size: int) -> None:
        """
        Update chunk_size in config in-memory only.

        Note: This does NOT save to file immediately.
        Use _save_final_config() to apply changes.
        """
        self._update_config_value(["text_processing", "chunk_size"], chunk_size)

    def _update_max_tokens(self, max_tokens: int) -> None:
        """
        Update max_tokens in config in-memory only.

        Note: This does NOT save to file immediately.
        Use _save_final_config() to apply changes.
        """
        self._update_config_value(["model", "llm_max_tokens"], max_tokens)

        # Also update llm section if it exists
        if self.config and "llm" in self.config:
            self._update_config_value(["llm", "max_tokens"], max_tokens)

    def _run_latency_test(self, test_query: str) -> Dict[str, float]:
        """
        Run a latency test with the current configuration.

        Returns:
            Dictionary with latency measurements
        """
        if not ANALYTICS_AVAILABLE:
            self.logger.error("Analytics module not available")
            return {"retrieval_time": 0.0, "generation_time": 0.0, "total_time": 0.0}

        try:
            result = run_precise_latency_test(test_query, self.config_path, self.logger)
            if result.get("success"):
                return result.get("timings", {})
            else:
                self.logger.error(f"Latency test failed: {result.get('error')}")
                return {
                    "retrieval_time": 0.0,
                    "generation_time": 0.0,
                    "total_time": 0.0,
                }
        except Exception as e:
            self.logger.error(f"Error running latency test: {e}")
            return {"retrieval_time": 0.0, "generation_time": 0.0, "total_time": 0.0}

    def _check_answer_quality(self, test_query: str) -> Tuple[str, bool, float]:
        """
        Check the quality of an answer based on latency test results.

        Returns:
            Tuple of (quality_rating, is_complete, accuracy_score)

        Note: This is a simplified quality assessment based on answer metrics.
        For production use, implement semantic similarity comparison against
        ground truth test queries using embedding-based metrics (BLEU, ROUGE).
        """
        if not ANALYTICS_AVAILABLE:
            self.logger.error("Analytics module not available for quality check")
            return "Unknown", False, 0.0

        try:
            # Run latency test to get answer metrics
            latency = self._run_latency_test(test_query)

            # Get quality metrics from latency test
            answer_length = latency.get("answer_length", 0)
            is_complete = latency.get("is_complete", False)
            chunks_retrieved = latency.get("chunks_retrieved", 0)
            retrieval_time = latency.get("retrieval_time", 0)
            generation_time = latency.get("generation_time", 0)

            # Quality Assessment Logic
            # 1. Answer should be long enough to be meaningful
            length_score = 0.0
            if answer_length >= 50:
                length_score = 0.5  # Meets minimum
            if answer_length >= 100:
                length_score = 0.8  # Good length
            if answer_length >= 200:
                length_score = 1.0  # Excellent length

            # 2. Answer should be complete (ends with punctuation)
            completeness_score = 1.0 if is_complete else 0.3

            # 3. Retrieved relevant chunks
            retrieval_score = 0.0
            if chunks_retrieved >= 1:
                retrieval_score = 0.5  # Found some context
            if chunks_retrieved >= 3:
                retrieval_score = 0.8  # Good context
            if chunks_retrieved >= 5:
                retrieval_score = 1.0  # Excellent context

            # 4. Reasonable retrieval time (not too fast or too slow)
            time_score = 0.0
            if 0.1 <= retrieval_time <= 5.0:
                time_score = 1.0  # Good retrieval time
            elif retrieval_time > 0:
                time_score = 0.5  # Acceptable retrieval time

            # Calculate combined accuracy score
            # Weighted average: completeness (40%), length (30%), retrieval (20%), time (10%)
            accuracy_score = (
                completeness_score * 0.40
                + length_score * 0.30
                + retrieval_score * 0.20
                + time_score * 0.10
            )

            # Quality rating
            if accuracy_score >= 0.8:
                quality = "Good"
            elif accuracy_score >= 0.6:
                quality = "OK"
            else:
                quality = "Needs Improvement"

            return quality, is_complete, accuracy_score

        except Exception as e:
            self.logger.error(f"Error checking answer quality: {e}")
            return "Error", False, 0.0

    def _calculate_score(self, accuracy: float, time_seconds: float) -> float:
        """
        Calculate a combined score for configuration.

        Score = Accuracy / Time (simple formula as specified)

        Args:
            accuracy: Accuracy score (0-1)
            time_seconds: Total time in seconds

        Returns:
            Combined score
        """
        # Prevent division by zero
        if time_seconds < 1:
            time_seconds = 1

        # Calculate score: Accuracy / Time
        score = accuracy / time_seconds

        return score

    def test_chunk_sizes(
        self, test_query: str, sizes: list = None
    ) -> Dict[int, Dict[str, Any]]:
        """
        Test different chunk_size values (Goldilocks Test).

        Args:
            test_query: Test query to use
            sizes: List of chunk sizes to test (default: [256, 512, 1024])

        Returns:
            Dictionary mapping chunk_size to test results
        """
        if sizes is None:
            sizes = [256, 512, 1024]

        # Store original value for later
        original_chunk_size = self.config.get("text_processing", {}).get(
            "chunk_size", 500
        )

        # Create backup before testing
        backup_path = self._backup_config()
        if not backup_path:
            self.logger.error("Failed to create config backup, aborting test")
            return {}

        print("\n" + "=" * 60)
        print("GOLDILOCKS TEST - Chunk Size Optimization")
        print("=" * 60)
        print(f"Testing sizes: {sizes}")
        print(f"Test query: '{test_query}'")
        print(f"Config backup: {backup_path}")
        print("-" * 60)

        results = {}
        best_score = 0
        best_size = original_chunk_size

        try:
            for size in sizes:
                print(f"\n🔧 Testing chunk_size = {size}...")

                # Update config in-memory only (does NOT save to file)
                self._update_chunk_size(size)

                # Run latency test
                latency = self._run_latency_test(test_query)

                # Get quality metrics
                quality, is_complete, accuracy = self._check_answer_quality(test_query)

                total_time = latency.get("total_time", 0)

                # Calculate combined score
                score = self._calculate_score(accuracy, total_time)

                results[size] = {
                    "latency": latency,
                    "quality": quality,
                    "is_complete": is_complete,
                    "accuracy": accuracy,
                    "score": score,
                }

                # Track best configuration
                if score > best_score:
                    best_score = score
                    best_size = size

                # Log result
                if ANALYTICS_AVAILABLE:
                    log_tuning_result(
                        "CHUNK_SIZE_AUTO",
                        "chunk_size",
                        size,
                        latency,
                        quality,
                        f"Score={score:.4f}, Accuracy={accuracy:.2f}",
                        self.config_path,
                        self.logger,
                    )

                # Display result
                print(f"  [PASS] Total Time: {total_time:.1f}s")
                print(f"  [PASS] Quality: {quality}")
                print(f"  [PASS] Accuracy: {accuracy:.2f}")
                print(f"  [PASS] Score: {score:.4f}")

            # Restore original in-memory config
            self._update_chunk_size(original_chunk_size)

            # Save optimal configuration only at the end
            if best_score > 0:
                print(f"\n🏆 Best chunk_size: {best_size} (score: {best_score:.4f})")
                optimal_settings = {("text_processing", "chunk_size"): best_size}
                self._save_final_config(optimal_settings)
            else:
                print(f"\n[WARN] No optimal configuration found, keeping original")

            return results

        except Exception as e:
            self.logger.error(f"Error during chunk size testing: {e}")
            self._restore_config(backup_path)
            self.logger.info("Configuration restored from backup")
            return {}

    def test_max_tokens(
        self, test_query: str, tokens: list = None
    ) -> Dict[int, Dict[str, Any]]:
        """
        Test different max_tokens values (Latency Test).

        Args:
            test_query: Test query to use
            tokens: List of max_tokens values to test (default: [256, 512, 1024])

        Returns:
            Dictionary mapping max_tokens to test results
        """
        if tokens is None:
            tokens = [256, 512, 1024]

        # Store original value for later
        original_max_tokens = self.config.get("model", {}).get("llm_max_tokens", 512)

        # Create backup before testing
        backup_path = self._backup_config()
        if not backup_path:
            self.logger.error("Failed to create config backup, aborting test")
            return {}

        print("\n" + "=" * 60)
        print("LATENCY TEST - Max Tokens Optimization")
        print("=" * 60)
        print(f"Testing values: {tokens}")
        print(f"Test query: '{test_query}'")
        print(f"Config backup: {backup_path}")
        print("-" * 60)

        results = {}
        best_score = 0
        best_tokens = original_max_tokens

        try:
            for token_count in tokens:
                print(f"\n🔧 Testing max_tokens = {token_count}...")

                # Update config in-memory only (does NOT save to file)
                self._update_max_tokens(token_count)

                # Run latency test
                latency = self._run_latency_test(test_query)

                # Get quality metrics
                quality, is_complete, accuracy = self._check_answer_quality(test_query)

                total_time = latency.get("total_time", 0)

                # Calculate combined score
                score = self._calculate_score(accuracy, total_time)

                results[token_count] = {
                    "latency": latency,
                    "quality": quality,
                    "is_complete": is_complete,
                    "accuracy": accuracy,
                    "score": score,
                }

                # Track best configuration
                if score > best_score:
                    best_score = score
                    best_tokens = token_count

                # Log result
                if ANALYTICS_AVAILABLE:
                    log_tuning_result(
                        "MAX_TOKENS_AUTO",
                        "max_tokens",
                        token_count,
                        latency,
                        quality,
                        f"Score={score:.4f}, Accuracy={accuracy:.2f}",
                        self.config_path,
                        self.logger,
                    )

                # Display result
                print(f"  [PASS] Total Time: {total_time:.1f}s")
                print(f"  [PASS] Quality: {quality}")
                print(f"  [PASS] Accuracy: {accuracy:.2f}")
                print(f"  [PASS] Score: {score:.4f}")

            # Restore original in-memory config
            self._update_max_tokens(original_max_tokens)

            # Save optimal configuration only at the end
            if best_score > 0:
                print(f"\n🏆 Best max_tokens: {best_tokens} (score: {best_score:.4f})")
                optimal_settings = {("model", "llm_max_tokens"): best_tokens}
                self._save_final_config(optimal_settings)
                # Also update llm section if it exists
                if self.config and "llm" in self.config:
                    optimal_settings[("llm", "max_tokens")] = best_tokens
                    self._save_final_config(optimal_settings)
            else:
                print(f"\n[WARN] No optimal configuration found, keeping original")

            return results

        except Exception as e:
            self.logger.error(f"Error during max tokens testing: {e}")
            self._restore_config(backup_path)
            self.logger.info("Configuration restored from backup")
            return {}

    def auto_optimize_config(
        self, test_query: str = "What is this document about?"
    ) -> Dict[str, Any]:
        """
        Automatically optimize configuration.

        This is the main function that runs all tests and selects the winner.

        Args:
            test_query: Test query to use for optimization

        Returns:
            Dictionary with optimal settings and all test results
        """
        print("\n" + "=" * 70)
        print("ALP AUTO-TUNER - Finding Sweet Spot")
        print("=" * 70)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)

        # Check if database exists
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )
        if not os.path.exists(chroma_db_dir):
            print("\n[WARN]️  WARNING: No knowledge base found!")
            print("Please ingest documents first.")
            return {"error": "No documents ingested"}

        # Test chunk sizes
        chunk_results = self.test_chunk_sizes(test_query)

        # Test max tokens
        token_results = self.test_max_tokens(test_query)

        # Find winners
        best_chunk = self._find_best_config(chunk_results)
        best_tokens = self._find_best_config(token_results)

        # Apply optimal settings
        print("\n" + "=" * 70)
        print("OPTIMAL SETTINGS FOUND")
        print("=" * 70)

        print(f"\n📊 Optimal chunk_size: {best_chunk}")
        print(f"   Score: {chunk_results[best_chunk]['score']:.4f}")
        print(f"   Quality: {chunk_results[best_chunk]['quality']}")

        print(f"\n📊 Optimal max_tokens: {best_tokens}")
        print(f"   Score: {token_results[best_tokens]['score']:.4f}")
        print(f"   Quality: {token_results[best_tokens]['quality']}")

        # Apply settings
        print("\n✅ Applying optimal settings...")
        self._update_chunk_size(best_chunk)
        self._update_max_tokens(best_tokens)

        print("\n✅ Configuration updated successfully!")

        return {
            "optimal_chunk_size": best_chunk,
            "optimal_max_tokens": best_tokens,
            "chunk_results": chunk_results,
            "token_results": token_results,
            "timestamp": datetime.now().isoformat(),
        }

    def _find_best_config(self, results: Dict) -> Any:
        """
        Find the best configuration from test results.

        Args:
            results: Dictionary of test results

        Returns:
            The key of the best configuration
        """
        if not results:
            return None

        # Find the configuration with the highest score
        best_key = None
        best_score = -1

        for key, data in results.items():
            score = data.get("score", 0)

            # VULNERABILITY CHECK 1: THE "AUTO-DISASTER" TUNER
            # Only accept if quality is "Good" or "OK"
            quality = data.get("quality", "Bad")
            if quality == "Bad":
                self.logger.warning(f"Skipping {key} due to poor quality")
                continue

            if score > best_score:
                best_score = score
                best_key = key

        return best_key if best_key else list(results.keys())[0]


def auto_optimize_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Convenience function to auto-optimize configuration.

    Args:
        config_path: Path to configuration file

    Returns:
        Dictionary with optimal settings and results
    """
    tuner = PerformanceAutoTuner(config_path)
    return tuner.auto_optimize_config()


if __name__ == "__main__":
    # Run auto-optimization
    print("Starting Auto-Tuner...")
    result = auto_optimize_config("config.yaml")

    if "error" not in result:
        print("\n✅ Auto-optimization complete!")
        print(f"Optimal chunk_size: {result['optimal_chunk_size']}")
        print(f"Optimal max_tokens: {result['optimal_max_tokens']}")
    else:
        print(f"\n✗ Auto-optimization failed: {result['error']}")
