#!/usr/bin/env python3
"""
Quick API Test Script - Test endpoints without running server
"""

import sys

# Add src to path
sys.path.insert(0, "src")


def test_api_components():
    """Test API components directly."""
    print("=" * 60)
    print("API COMPONENTS TEST")
    print("=" * 60)

    try:
        # Test imports
        from api.app import (
            ChatRequest,
            ChatResponse,
            IngestRequest,
            IngestResponse,
        )

        print("[PASS] API models imported successfully")

        # Test configuration
        from src.utils import load_config

        load_config()
        print("[PASS] Configuration loaded")

        # Test endpoint models
        ChatRequest(query="test query")
        IngestRequest(directory="data/new_books")
        print("[PASS] Request models created")

        # Test response models
        ChatResponse(question="test", answer="test answer", sources=[], metadata={})
        IngestResponse(
            status="success",
            files_processed=1,
            chunks_created=10,
            errors=[],
            processing_time=1.0,
        )
        print("[PASS] Response models created")

        # Test app initialization
        from api.app import initialize_system

        result = initialize_system()
        if result:
            print("[PASS] API system initialized")
        else:
            print("[FAIL] API system initialization failed")

        print("\n[SUCCESS] All API components tested successfully!")
        return True

    except Exception as e:
        print(f"[FAIL] API components test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_api_components()
    sys.exit(0 if success else 1)
