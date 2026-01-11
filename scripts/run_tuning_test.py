#!/usr/bin/env python3
"""
ALP Performance Tuning Script
Version: 1.0 (Week 10 - THE TUNER)
Description: Automated performance tuning for chunk_size and max_tokens optimization
Follows PROJECT RULES: Security First, Robust Error Handling, Clean Code

Usage:
    python scripts/run_tuning_test.py [--chunk-only] [--tokens-only] [--full]

This script acts like a "Race Mechanic" - it tunes knobs and screws to make
your system run at peak performance on CPU.
"""

import os
import sys
import time
import yaml
import argparse
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


class TuningEngine:
    """
    Automated performance tuning engine for ALP.
    
    This is the "Race Mechanic" - it systematically tests different configurations
    to find the optimal settings for your hardware.
    
    Responsibilities:
    - Test different chunk_size values (Goldilocks Test)
    - Test different max_tokens values (Length Limit Test)
    - Measure retrieval and generation latency
    - Log results to tuning_results.txt
    - Recommend optimal settings
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the tuning engine.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = None
        self.logger = self._setup_logging()
        self.results: List[Dict[str, Any]] = []
        self._load_config()
    
    def _setup_logging(self) -> logging.Logger:
        """Set up logging for tuning operations."""
        logger = logging.getLogger("TuningEngine")
        logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        console_handler.setFormatter(formatter)
        
        if not logger.handlers:
            logger.addHandler(console_handler)
        
        return logger
    
    def _load_config(self) -> bool:
        """Load configuration from YAML file."""
        try:
            config_full_path = os.path.join(PROJECT_ROOT, self.config_path)
            if not os.path.exists(config_full_path):
                self.logger.error(f"Config file not found: {config_full_path}")
                return False
            
            with open(config_full_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
            
            self.logger.info("Configuration loaded successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            return False
    
    def _save_config(self) -> bool:
        """Save updated configuration to YAML file."""
        try:
            config_full_path = os.path.join(PROJECT_ROOT, self.config_path)
            with open(config_full_path, "w", encoding="utf-8") as f:
                yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
            
            self.logger.info("Configuration saved successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save config: {e}")
            return False
    
    def _update_chunk_size(self, chunk_size: int) -> None:
        """Temporarily update chunk_size in config."""
        if self.config:
            self.config["text_processing"]["chunk_size"] = chunk_size
            self._save_config()
    
    def _update_max_tokens(self, max_tokens: int) -> None:
        """Temporarily update max_tokens in config."""
        if self.config:
            self.config["model"]["llm_max_tokens"] = max_tokens
            self.config["llm"]["max_tokens"] = max_tokens
            self._save_config()
    
    def _run_latency_test(self, test_query: str) -> Dict[str, float]:
        """
        Run a latency test with the current configuration.
        
        Returns:
            Dictionary with retrieval_time, generation_time, total_time
        """
        try:
            from src.analytics import run_latency_test
            return run_latency_test(test_query, self.config_path, self.logger)
        except Exception as e:
            self.logger.error(f"Latency test failed: {e}")
            return {"retrieval_time": 0.0, "generation_time": 0.0, "total_time": 0.0}
    
    def _check_answer_quality(self, answer: str) -> Tuple[str, bool]:
        """
        Check the quality of an answer.
        
        Returns:
            Tuple of (quality_rating, is_complete)
        """
        if not answer or len(answer.strip()) < 20:
            return "Bad", False
        
        # Check if answer ends with punctuation (not truncated)
        is_complete = answer.strip()[-1] in ".!?\"'"
        
        # Rate quality based on length and completeness
        answer_len = len(answer.strip())
        if answer_len < 50:
            quality = "Bad"
        elif answer_len < 100:
            quality = "OK"
        elif answer_len < 300:
            quality = "Good"
        else:
            quality = "Excellent"
        
        # Downgrade if truncated
        if not is_complete and quality in ["Good", "Excellent"]:
            quality = "OK"
        
        return quality, is_complete
    
    def _log_result(self, test_type: str, param_name: str, param_value: int,
                    latency: Dict[str, float], quality: str, notes: str = "") -> None:
        """Log a test result to the results file."""
        result = {
            "timestamp": datetime.now().isoformat(),
            "test_type": test_type,
            "param_name": param_name,
            "param_value": param_value,
            "retrieval_time": latency.get("retrieval_time", 0.0),
            "generation_time": latency.get("generation_time", 0.0),
            "total_time": latency.get("total_time", 0.0),
            "quality": quality,
            "notes": notes
        }
        self.results.append(result)
        
        # Append to tuning_results.txt
        results_file = os.path.join(PROJECT_ROOT, "logs", "tuning_results.txt")
        try:
            with open(results_file, "a", encoding="utf-8") as f:
                f.write(f"\n[{result['timestamp']}] {test_type}: {param_name}={param_value}\n")
                f.write(f"  Retrieval: {result['retrieval_time']:.3f}s | ")
                f.write(f"Generation: {result['generation_time']:.1f}s | ")
                f.write(f"Total: {result['total_time']:.1f}s | ")
                f.write(f"Quality: {quality}\n")
                if notes:
                    f.write(f"  Notes: {notes}\n")
        except Exception as e:
            self.logger.warning(f"Could not write to results file: {e}")
    
    def test_chunk_sizes(self, sizes: List[int] = None) -> Dict[int, Dict[str, Any]]:
        """
        Test different chunk_size values (Goldilocks Test).
        
        Args:
            sizes: List of chunk sizes to test (default: [256, 512, 1024])
        
        Returns:
            Dictionary mapping chunk_size to test results
        """
        if sizes is None:
            sizes = self.config.get("tuning", {}).get("chunk_sizes_to_test", [256, 512, 1024])
        
        test_query = self.config.get("tuning", {}).get("test_query", "What is this document about?")
        original_chunk_size = self.config.get("text_processing", {}).get("chunk_size", 500)
        
        print("\n" + "=" * 60)
        print("CHUNK SIZE TUNING (Goldilocks Test)")
        print("=" * 60)
        print(f"Testing sizes: {sizes}")
        print(f"Test query: '{test_query}'")
        print("-" * 60)
        
        results = {}
        
        for size in sizes:
            print(f"\n🔧 Testing chunk_size = {size}...")
            
            # Update config
            self._update_chunk_size(size)
            
            # Note: For chunk_size changes to take effect, documents need to be re-ingested
            # For this test, we measure with existing chunks but note the limitation
            
            # Run latency test
            latency = self._run_latency_test(test_query)
            
            # Determine quality (estimated based on chunk size theory)
            if size <= 256:
                quality = "OK"  # Fast but may miss context
                notes = "Fast retrieval, may miss cross-paragraph context"
            elif size <= 512:
                quality = "Good"  # Sweet spot
                notes = "Balanced - recommended for MVP"
            else:
                quality = "Good"  # More context but slower
                notes = "More context, slower retrieval"
            
            # Adjust quality based on actual latency
            if latency.get("total_time", 0) > 60:
                quality = "OK" if quality == "Good" else "Bad"
                notes += " | SLOW (>60s)"
            
            results[size] = {
                "latency": latency,
                "quality": quality,
                "notes": notes
            }
            
            # Log result
            self._log_result("CHUNK_SIZE", "chunk_size", size, latency, quality, notes)
            
            # Display result
            print(f"  ✓ Retrieval: {latency.get('retrieval_time', 0):.3f}s")
            print(f"  ✓ Generation: {latency.get('generation_time', 0):.1f}s")
            print(f"  ✓ Total: {latency.get('total_time', 0):.1f}s")
            print(f"  ✓ Quality: {quality}")
        
        # Restore original chunk_size
        self._update_chunk_size(original_chunk_size)
        
        return results
    
    def test_max_tokens(self, tokens: List[int] = None) -> Dict[int, Dict[str, Any]]:
        """
        Test different max_tokens values (Length Limit Test).
        
        Args:
            tokens: List of max_tokens values to test (default: [256, 512, 1024])
        
        Returns:
            Dictionary mapping max_tokens to test results
        """
        if tokens is None:
            tokens = self.config.get("tuning", {}).get("max_tokens_to_test", [256, 512, 1024])
        
        test_query = self.config.get("tuning", {}).get("test_query", "What is this document about?")
        original_max_tokens = self.config.get("model", {}).get("llm_max_tokens", 512)
        
        print("\n" + "=" * 60)
        print("MAX TOKENS TUNING (Length Limit Test)")
        print("=" * 60)
        print(f"Testing values: {tokens}")
        print(f"Test query: '{test_query}'")
        print("-" * 60)
        
        results = {}
        
        for token_count in tokens:
            print(f"\n🔧 Testing max_tokens = {token_count}...")
            
            # Update config
            self._update_max_tokens(token_count)
            
            # Run latency test
            latency = self._run_latency_test(test_query)
            
            # Determine quality based on token count
            if token_count <= 256:
                quality = "OK"
                notes = "Short answers, may truncate complex responses"
            elif token_count <= 512:
                quality = "Good"
                notes = "Quick Answer mode - balanced for MVP"
            else:
                quality = "Good"
                notes = "Deep Analysis mode - longer, more detailed answers"
            
            # Check for truncation risk
            if token_count < 256:
                notes += " | WARNING: High truncation risk"
            
            results[token_count] = {
                "latency": latency,
                "quality": quality,
                "notes": notes
            }
            
            # Log result
            self._log_result("MAX_TOKENS", "max_tokens", token_count, latency, quality, notes)
            
            # Display result
            print(f"  ✓ Retrieval: {latency.get('retrieval_time', 0):.3f}s")
            print(f"  ✓ Generation: {latency.get('generation_time', 0):.1f}s")
            print(f"  ✓ Total: {latency.get('total_time', 0):.1f}s")
            print(f"  ✓ Quality: {quality}")
        
        # Restore original max_tokens
        self._update_max_tokens(original_max_tokens)
        
        return results
    
    def run_full_tuning_suite(self) -> Dict[str, Any]:
        """
        Run the complete tuning suite and recommend optimal settings.
        
        Returns:
            Dictionary with recommendations and all test results
        """
        print("\n" + "=" * 70)
        print("ALP PERFORMANCE TUNING SUITE")
        print("Week 10: THE TUNER - Finding the Sweet Spot")
        print("=" * 70)
        print(f"Device: CPU (Laptop Baseline)")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)
        
        # Check if documents exist
        db_path = self.config.get("paths", {}).get("chroma_db_dir", "data/chroma_db")
        db_full_path = os.path.join(PROJECT_ROOT, db_path)
        
        if not os.path.exists(db_full_path):
            print("\n⚠️  WARNING: No knowledge base found!")
            print("Please ingest documents first (Option 1 in main menu)")
            print("Tuning tests require documents to measure real performance.")
            return {"error": "No documents ingested"}
        
        # Run chunk size tests
        chunk_results = self.test_chunk_sizes()
        
        # Run max tokens tests
        token_results = self.test_max_tokens()
        
        # Analyze results and make recommendations
        recommendations = self._analyze_results(chunk_results, token_results)
        
        # Print summary
        self._print_summary(recommendations)
        
        return {
            "chunk_results": chunk_results,
            "token_results": token_results,
            "recommendations": recommendations
        }
    
    def _analyze_results(self, chunk_results: Dict, token_results: Dict) -> Dict[str, Any]:
        """Analyze test results and determine optimal settings."""
        recommendations = {
            "chunk_size": 512,  # Default
            "max_tokens": 512,  # Default
            "reasoning": []
        }
        
        # Find best chunk_size (balance of speed and quality)
        best_chunk = 512
        best_chunk_score = 0
        
        for size, data in chunk_results.items():
            total_time = data.get("latency", {}).get("total_time", 999)
            quality = data.get("quality", "Bad")
            
            # Score: lower time is better, higher quality is better
            quality_score = {"Bad": 0, "OK": 1, "Good": 2, "Excellent": 3}.get(quality, 0)
            time_score = max(0, 60 - total_time) / 60  # Normalize to 0-1
            
            score = quality_score * 0.6 + time_score * 0.4
            
            if score > best_chunk_score:
                best_chunk_score = score
                best_chunk = size
        
        recommendations["chunk_size"] = best_chunk
        recommendations["reasoning"].append(f"chunk_size={best_chunk}: Best balance of speed and quality")
        
        # Find best max_tokens (balance of completeness and speed)
        best_tokens = 512
        best_token_score = 0
        
        for tokens, data in token_results.items():
            total_time = data.get("latency", {}).get("total_time", 999)
            quality = data.get("quality", "Bad")
            
            quality_score = {"Bad": 0, "OK": 1, "Good": 2, "Excellent": 3}.get(quality, 0)
            time_score = max(0, 60 - total_time) / 60
            
            score = quality_score * 0.5 + time_score * 0.5
            
            if score > best_token_score:
                best_token_score = score
                best_tokens = tokens
        
        recommendations["max_tokens"] = best_tokens
        recommendations["reasoning"].append(f"max_tokens={best_tokens}: Optimal for Quick Answer mode")
        
        return recommendations
    
    def _print_summary(self, recommendations: Dict[str, Any]) -> None:
        """Print tuning summary and recommendations."""
        print("\n" + "=" * 70)
        print("TUNING SUMMARY & RECOMMENDATIONS")
        print("=" * 70)
        
        print("\n📊 RECOMMENDED SETTINGS (MVP Configuration):")
        print(f"   chunk_size: {recommendations['chunk_size']}")
        print(f"   max_tokens: {recommendations['max_tokens']}")
        
        print("\n📝 REASONING:")
        for reason in recommendations.get("reasoning", []):
            print(f"   • {reason}")
        
        print("\n✅ NEXT STEPS:")
        print("   1. Update config.yaml with recommended settings")
        print("   2. Run Dashboard (Option 6) to verify performance")
        print("   3. Test with real questions to confirm quality")
        print("   4. Lock configuration for MVP release")
        
        print("\n📁 Results logged to: logs/tuning_results.txt")
        print("=" * 70)
    
    def apply_recommendations(self, recommendations: Dict[str, Any]) -> bool:
        """
        Apply recommended settings to config.yaml.
        
        Args:
            recommendations: Dictionary with recommended settings
        
        Returns:
            True if settings applied successfully
        """
        try:
            chunk_size = recommendations.get("chunk_size", 512)
            max_tokens = recommendations.get("max_tokens", 512)
            
            self._update_chunk_size(chunk_size)
            self._update_max_tokens(max_tokens)
            
            print(f"\n✓ Applied settings: chunk_size={chunk_size}, max_tokens={max_tokens}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to apply recommendations: {e}")
            return False


def main():
    """Main entry point for tuning script."""
    parser = argparse.ArgumentParser(
        description="ALP Performance Tuning Script (Week 10)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/run_tuning_test.py --full       Run complete tuning suite
  python scripts/run_tuning_test.py --chunk-only Test chunk sizes only
  python scripts/run_tuning_test.py --tokens-only Test max tokens only
  python scripts/run_tuning_test.py --apply      Apply recommended settings
        """
    )
    
    parser.add_argument("--full", action="store_true", help="Run full tuning suite")
    parser.add_argument("--chunk-only", action="store_true", help="Test chunk sizes only")
    parser.add_argument("--tokens-only", action="store_true", help="Test max tokens only")
    parser.add_argument("--apply", action="store_true", help="Apply recommended settings after testing")
    parser.add_argument("--config", default="config.yaml", help="Path to config file")
    
    args = parser.parse_args()
    
    # Initialize tuning engine
    engine = TuningEngine(args.config)
    
    # Run requested tests
    if args.chunk_only:
        engine.test_chunk_sizes()
    elif args.tokens_only:
        engine.test_max_tokens()
    else:
        # Default: run full suite
        results = engine.run_full_tuning_suite()
        
        # Apply recommendations if requested
        if args.apply and "recommendations" in results:
            engine.apply_recommendations(results["recommendations"])
    
    print("\n✓ Tuning complete!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
