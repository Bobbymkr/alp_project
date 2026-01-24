"""
Performance Tuning Module for ALP
Version: 1.0
Description: Performance optimization and tuning functionalities
Separated from main application for better maintainability
"""

import logging
import os
import subprocess
import sys
from typing import Any, Dict

# Rich imports for display
try:
    from rich.console import Console

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

# Import ALP modules
from src.analytics import get_tuning_config, log_tuning_result, run_precise_latency_test
from src.cli import ALPCLI
from src.utils import load_config


class ALPPerformanceTuner:
    """
    Performance tuning and optimization module for ALP.

    Handles all performance-related operations including:
    - Baseline performance checks
    - Chunk size optimization (Goldilocks test)
    - Max tokens optimization (Latency test)
    - Automated tuning suite
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize performance tuner with configuration and logger."""
        self.config = config
        self.logger = logger
        self.console = Console() if RICH_AVAILABLE else None

    def handle_performance_tuning_menu(self, cli_interface: ALPCLI) -> bool:
        """
        Handle the performance tuning menu and user choices.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True to continue in tuning menu, False to exit to main menu
        """
        # Check if database exists
        chroma_db_dir = self.config.get("paths", {}).get(
            "chroma_db_dir", "data/chroma_db"
        )
        if not os.path.exists(chroma_db_dir):
            cli_interface.display_error("No knowledge base found!")
            cli_interface.display_info(
                "Please ingest documents first (Option 1: Ingest New Books)"
            )
            cli_interface.prompt_continue()
            return False

        while True:
            choice = cli_interface.display_performance_tuning_menu()

            if choice == "0":
                return True  # Signal to return to main menu
            elif choice == "1":
                self._run_baseline_check(cli_interface)
            elif choice == "2":
                self._run_chunk_size_test(cli_interface)
            elif choice == "3":
                self._run_max_tokens_test(cli_interface)
            elif choice == "4":
                self._show_tuning_config(cli_interface)
            elif choice == "5":
                self._view_tuning_log(cli_interface)
            elif choice == "6":
                self._run_automated_tuning(cli_interface)
            else:
                cli_interface.display_error("Invalid choice. Please try again.")

    def _run_baseline_check(self, cli_interface) -> None:
        """Run baseline performance check."""
        print("\n" + "-" * 60)
        print("BASELINE CHECK - Measuring Current Performance")
        print("-" * 60)

        # Show current config
        tuning_config = get_tuning_config("config.yaml", self.logger)
        print("\nCurrent Settings:")
        print(f"  • Chunk Size: {tuning_config.get('chunk_size', 'Unknown')}")
        print(f"  • Max Tokens: {tuning_config.get('max_tokens', 'Unknown')}")
        print(f"  • Device: {tuning_config.get('device', 'Unknown')}")

        print("\n⏳ Running performance test...")
        print("   (This may take 30-60 seconds on CPU)")

        # Run test
        result = run_precise_latency_test(
            "What is this document about?", "config.yaml", self.logger
        )

        if not result.get("success"):
            print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown error')}")
            cli_interface.prompt_continue()
            return

        self._display_baseline_results(result, cli_interface)
        cli_interface.prompt_continue()

    def _display_baseline_results(self, result: Dict[str, Any], cli_interface) -> None:
        """Display baseline test results."""
        timings = result.get("timings", {})
        quality = result.get("quality", {})
        vulnerabilities = result.get("vulnerabilities", [])

        print("\n" + "=" * 60)
        print("BASELINE RESULTS")
        print("=" * 60)

        retrieval_time = timings.get("retrieval_time", 0)
        generation_time = timings.get("generation_time", 0)
        total_time = timings.get("total_time", 0)

        # Retrieval assessment
        if retrieval_time < 1:
            retrieval_status = "🟢 FAST (<1s)"
        elif retrieval_time < 2:
            retrieval_status = "🟡 OK (1-2s)"
        else:
            retrieval_status = "🔴 SLOW (>2s)"

        # Generation assessment
        if generation_time < 30:
            generation_status = "🟢 FAST (<30s)"
        elif generation_time < 60:
            generation_status = "🟡 OK (30-60s)"
        else:
            generation_status = "🔴 SLOW (>60s)"

        print(f"\n📊 Retrieval Time: {retrieval_time:.3f}s {retrieval_status}")
        print(f"📊 Generation Time: {generation_time:.1f}s {generation_status}")
        print(f"📊 Total Time: {total_time:.1f}s")
        print(f"📊 Quality Rating: {quality.get('rating', 'Unknown')}")
        print(f"📊 Answer Complete: {'Yes' if quality.get('is_complete') else 'No'}")

        # Show vulnerabilities
        if vulnerabilities:
            print("\n⚠️  VULNERABILITIES DETECTED:")
            for vuln in vulnerabilities:
                print(f"   • {vuln}")
        else:
            print("\n[PASS] No vulnerabilities detected")

        # Target assessment
        print("\n" + "-" * 60)
        print("TARGET ASSESSMENT (CPU Baseline)")
        print("-" * 60)
        retrieval_pass = "[PASS]" if retrieval_time < 1 else "[FAIL]"
        generation_pass = "[PASS]" if generation_time < 60 else "[FAIL]"
        quality_pass = (
            "[PASS]" if quality.get("rating") in ["Good", "Excellent"] else "[FAIL]"
        )

        print(f"  Retrieval Target: < 1 second {retrieval_pass}")
        print(f"  Generation Target: < 60 seconds {generation_pass}")
        print(f"  Quality Target: Good or better {quality_pass}")

    def _run_chunk_size_test(self, cli_interface) -> None:
        """Run Goldilocks test for chunk size tuning."""
        print("\n" + "-" * 60)
        print("GOLDILOCKS TEST - Chunk Size Tuning")
        print("-" * 60)
        print("\nThis test helps find the optimal chunk_size.")
        print("  • 256 (Small): Fast, but might miss context")
        print("  • 512 (Medium): Usually the 'Sweet Spot'")
        print("  • 1024 (Large): Slow, but more context")
        print("\n⚠️  Note: This test requires manual config.yaml changes")
        print("   between tests. We'll guide you through it.")

        test_values = [256, 512, 1024]
        results = []

        for chunk_size in test_values:
            print(f"\n{'=' * 60}")
            print(f"TEST: chunk_size = {chunk_size}")
            print(f"{'=' * 60}")

            cli_interface.prompt_config_change("chunk_size", chunk_size)

            if not cli_interface.prompt_ready(f"test chunk_size={chunk_size}"):
                print(f"Skipping chunk_size={chunk_size}")
                continue

            print(f"\n⏳ Running test with chunk_size={chunk_size}...")

            # Reload config
            self.config = load_config()

            result = run_precise_latency_test(
                "What is this document about?", "config.yaml", self.logger
            )

            if result.get("success"):
                timings = result.get("timings", {})
                quality = result.get("quality", {})

                total_time = timings.get("total_time", 0)
                rating = quality.get("rating", "Unknown")

                print(f"\n[PASS] Result: Time={total_time:.1f}s | Quality={rating}")

                results.append(
                    {"chunk_size": chunk_size, "time": total_time, "quality": rating}
                )

                # Log result
                log_tuning_result(
                    "CHUNK_SIZE",
                    "chunk_size",
                    chunk_size,
                    timings,
                    rating,
                    "",
                    "config.yaml",
                    self.logger,
                )
            else:
                print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown')}")

        # Summary
        if results:
            self._display_chunk_size_summary(results, cli_interface)

        cli_interface.prompt_continue()

    def _display_chunk_size_summary(self, results: list, cli_interface) -> None:
        """Display chunk size test summary."""
        print("\n" + "=" * 60)
        print("GOLDILOCKS TEST SUMMARY")
        print("=" * 60)
        for r in results:
            print(
                f"  chunk_size={r['chunk_size']}: Time={r['time']:.1f}s | Quality={r['quality']}"
            )

        # Recommendation
        good_results = [r for r in results if r["quality"] in ["Good", "Excellent"]]
        if good_results:
            fastest = min(good_results, key=lambda x: x["time"])
            print(f"\n💡 RECOMMENDATION: Use chunk_size={fastest['chunk_size']}")
            print("   (Fastest with Good/Excellent quality)")

    def _run_max_tokens_test(self, cli_interface) -> None:
        """Run latency test for max_tokens tuning."""
        print("\n" + "-" * 60)
        print("LATENCY TEST - Max Tokens Tuning")
        print("-" * 60)
        print("\nThis test helps find the optimal max_tokens.")
        print("  • 256: Very short answers, fastest")
        print("  • 512: Quick answers (recommended for MVP)")
        print("  • 1024: Detailed answers, slower")
        print("\n⚠️  Note: This test requires manual config.yaml changes")

        test_values = [256, 512, 1024]
        results = []

        for max_tokens in test_values:
            print(f"\n{'=' * 60}")
            print(f"TEST: max_tokens = {max_tokens}")
            print(f"{'=' * 60}")

            cli_interface.prompt_config_change("llm_max_tokens", max_tokens)

            if not cli_interface.prompt_ready(f"test max_tokens={max_tokens}"):
                print(f"Skipping max_tokens={max_tokens}")
                continue

            print(f"\n⏳ Running test with max_tokens={max_tokens}...")

            # Reload config
            self.config = load_config()

            result = run_precise_latency_test(
                "What is this document about?", "config.yaml", self.logger
            )

            if result.get("success"):
                timings = result.get("timings", {})
                quality = result.get("quality", {})

                generation_time = timings.get("generation_time", 0)
                total_time = timings.get("total_time", 0)
                rating = quality.get("rating", "Unknown")
                is_complete = quality.get("is_complete", False)

                print(
                    f"\n[PASS] Result: Gen={generation_time:.1f}s | Total={total_time:.1f}s | Quality={rating}"
                )
                print(
                    f"  Answer Complete: {'Yes' if is_complete else 'No (TRUNCATION WARNING)'}"
                )

                results.append(
                    {
                        "max_tokens": max_tokens,
                        "gen_time": generation_time,
                        "total_time": total_time,
                        "quality": rating,
                        "complete": is_complete,
                    }
                )

                # Log result
                log_tuning_result(
                    "MAX_TOKENS",
                    "max_tokens",
                    max_tokens,
                    timings,
                    rating,
                    f"Complete: {is_complete}",
                    "config.yaml",
                    self.logger,
                )
            else:
                print(f"\n[FAIL] Test failed: {result.get('error', 'Unknown')}")

        # Summary
        if results:
            self._display_max_tokens_summary(results, cli_interface)

        cli_interface.prompt_continue()

    def _display_max_tokens_summary(self, results: list, cli_interface) -> None:
        """Display max tokens test summary."""
        print("\n" + "=" * 60)
        print("LATENCY TEST SUMMARY")
        print("=" * 60)
        for r in results:
            complete_mark = "[PASS]" if r["complete"] else "[FAIL]"
            print(
                f"  max_tokens={r['max_tokens']}: Gen={r['gen_time']:.1f}s | Quality={r['quality']} | Complete={complete_mark}"
            )

        # Recommendation
        complete_results = [r for r in results if r["complete"]]
        if complete_results:
            fastest = min(complete_results, key=lambda x: x["gen_time"])
            print(f"\n💡 RECOMMENDATION: Use max_tokens={fastest['max_tokens']}")
            print("   (Fastest with complete answers)")
        else:
            print("\n⚠️  WARNING: No tests produced complete answers!")
            print("   Consider increasing max_tokens")

    def _show_tuning_config(self, cli_interface) -> None:
        """Display current tuning configuration."""
        print("\n" + "-" * 60)
        print("CURRENT TUNING CONFIGURATION")
        print("-" * 60)

        config = get_tuning_config("config.yaml", self.logger)

        print("\n📊 Text Processing:")
        print(f"   • chunk_size: {config.get('chunk_size', 'Unknown')}")
        print(f"   • chunk_overlap: {config.get('chunk_overlap', 'Unknown')}")

        print("\n📊 Model Settings:")
        print(f"   • max_tokens: {config.get('max_tokens', 'Unknown')}")
        print(f"   • temperature: {config.get('temperature', 'Unknown')}")
        print(f"   • device: {config.get('device', 'Unknown')}")

        print("\n📊 RAG Settings:")
        print(f"   • retrieval_top_k: {config.get('retrieval_top_k', 'Unknown')}")

        # Show tuning targets if defined
        targets = config.get("tuning_targets", {})
        if targets:
            print("\n📊 Tuning Targets:")
            print(
                f"   • retrieval_target: {targets.get('retrieval_target_seconds', 'Not set')}s"
            )
            print(
                f"   • generation_target: {targets.get('generation_target_seconds', 'Not set')}s"
            )

        cli_interface.prompt_continue()

    def _view_tuning_log(self, cli_interface) -> None:
        """View the tuning results log file."""
        results_file = "logs/tuning_results.txt"

        print("\n" + "-" * 60)
        print("TUNING RESULTS LOG")
        print("-" * 60)

        if not os.path.exists(results_file):
            print(f"\n[FAIL] No tuning results found at {results_file}")
            print("Run some tuning tests first!")
            cli_interface.prompt_continue()
            return

        try:
            with open(results_file, encoding="utf-8") as f:
                content = f.read()

            if content.strip():
                print(f"\n{content}")
            else:
                print("\n(Log file is empty)")
        except Exception as e:
            print(f"\n[FAIL] Error reading log: {e}")

        cli_interface.prompt_continue()

    def _run_automated_tuning(self, cli_interface) -> None:
        """Run the full automated tuning suite."""
        print("\n" + "-" * 60)
        print("AUTOMATED TUNING SUITE")
        print("-" * 60)
        print("\nThis will run the automated tuning script.")
        print("It tests multiple configurations and finds the optimal settings.")
        print("\n⚠️  This may take 10-30 minutes on CPU!")

        if not cli_interface.confirm_action("Proceed with automated tuning?"):
            print("Cancelled.")
            cli_interface.prompt_continue()
            return

        # Check if script exists
        script_path = "scripts/run_tuning_test.py"
        if not os.path.exists(script_path):
            print(f"\n[FAIL] Tuning script not found: {script_path}")
            cli_interface.prompt_continue()
            return

        print("\n⏳ Starting automated tuning...")
        print("=" * 60)

        try:
            result = subprocess.run(
                [sys.executable, script_path], capture_output=False, text=True
            )

            if result.returncode == 0:
                print("\n[PASS] Automated tuning completed!")
                print("Check logs/tuning_results.txt for detailed results.")
            else:
                print(f"\n[FAIL] Tuning script exited with code {result.returncode}")
        except Exception as e:
            print(f"\n[FAIL] Error running tuning script: {e}")

        cli_interface.prompt_continue()
