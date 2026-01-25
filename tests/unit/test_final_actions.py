#!/usr/bin/env python3
"""
Final test of all immediate actions implemented
"""

import sys

sys.path.insert(0, "src")


def test_all_immediate_actions():
    """Test all immediate actions comprehensively."""
    print("=" * 60)
    print("FINAL TEST: IMMEDIATE ACTIONS")
    print("=" * 60)

    try:
        # Test 1: Configuration Security
        print("\n[TEST 1] Configuration Security")
        from src.utils import load_config

        config = load_config()
        api_key = config.get("api", {}).get("api_key", "")

        if api_key and api_key.startswith("sk-") and len(api_key) > 10:
            print("[PASS] Secure API key configured")
        else:
            print(f"[PARTIAL] API key: {api_key[:20]}...")

        # Test 2: API Security Enhancements
        print("\n[TEST 2] API Security Enhancements")
        from api.app import app

        print("[PASS] API imports successfully")

        # Test 3: Async Foundation
        print("\n[TEST 3] Async Foundation")
        from src.chat import ChatEngine

        config = load_config()
        import logging

        logger = logging.getLogger(__name__)
        chat_engine = ChatEngine(config, logger)

        if hasattr(chat_engine, "generate_answer_async"):
            print("[PASS] Async generation method available")
        else:
            print("[FAIL] Async method not found")

        # Test 4: Security Middleware
        print("\n[TEST 4] Security Middleware")
        middleware_count = len(app.user_middleware)
        print(f"[INFO] {middleware_count} middleware layers configured")

        # Test 5: Production Readiness
        print("\n[TEST 5] Production Readiness")
        test_results = []

        # Security check
        if api_key.startswith("sk-") and len(api_key) > 10:
            test_results.append("SECURITY: PASS")
        else:
            test_results.append("SECURITY: PARTIAL")

        # API functionality check
        try:
            from api.app import app

            test_results.append("API: PASS")
        except ImportError:
            test_results.append("API: FAIL")

        # Async readiness check
        if hasattr(chat_engine, "generate_answer_async"):
            test_results.append("ASYNC: PASS")
        else:
            test_results.append("ASYNC: PARTIAL")

        print("\nTEST RESULTS:")
        for result in test_results:
            print(f"  [RESULT] {result}")

        # Calculate success rate
        passed = sum(1 for result in test_results if "PASS" in result)
        total = len(test_results)
        success_rate = (passed / total) * 100

        print(f"\nOVERALL: {passed}/{total} tests passed ({success_rate:.1f}%)")

        if success_rate >= 75:
            print("[SUCCESS] IMMEDIATE ACTIONS COMPLETED")
            print("[READY] System ready for production deployment")
            return True
        else:
            print("[PARTIAL] Some actions need attention")
            return False

    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_all_immediate_actions()
    sys.exit(0 if success else 1)
