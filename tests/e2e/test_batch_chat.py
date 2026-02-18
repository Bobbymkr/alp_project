#!/usr/bin/env python3
"""
Test script to verify the batch chat endpoint functionality.

SECURITY: API key must be set via ALP_API_KEY environment variable.
Run: export ALP_API_KEY=your-secure-key
"""

import os
import requests
import sys


def test_batch_chat():
    """Test the batch chat endpoint."""
    base_url = "http://localhost:8000"

    # SECURITY: Get API key from environment variable
    api_key = os.environ.get("ALP_API_KEY")
    if not api_key:
        print("ERROR: ALP_API_KEY environment variable not set.")
        print("Set it with: export ALP_API_KEY=your-secure-key")
        print(
            "Generate a key: python -c \"import secrets; print('sk-alp-' + secrets.token_urlsafe(32))\""
        )
        return False

    # Test queries
    queries = [
        "What is machine learning?",
        "How does deep learning work?",
        "What are neural networks?",
        "Explain supervised learning",
        "What is reinforcement learning?",
    ]

    print("Testing batch chat endpoint...")
    print(f"URL: {base_url}/chat/batch")
    print(f"Queries to test: {len(queries)}")
    print()

    try:
        # Make API call
        response = requests.post(
            f"{base_url}/chat/batch",
            headers={"X-API-Key": api_key},
            json={"queries": queries, "max_chunks": 3, "temperature": 0.7},
        )

        if response.status_code == 200:
            results = response.json()
            print("✅ Batch chat endpoint is working!")
            print()
            print(f"Results:")
            print(f"  Total queries: {results['total_queries']}")
            print(f"  Successful queries: {results['successful_queries']}")
            print(
                f"  Failed queries: {results['total_queries'] - results['successful_queries']}"
            )
            print(f"  Total processing time: {results['processing_time']:.2f} seconds")
            print(
                f"  Average time per query: {results['processing_time'] / results['total_queries']:.2f} seconds"
            )
            print()

            # Print individual results
            for i, result in enumerate(results["results"]):
                print(f"Query {i + 1}: {result['question'][:50]}...")
                if "error" in (result.get("metadata", {})):
                    print(f"  ❌ Error: {result['answer']}")
                else:
                    print(f"  ✅ Success")
                    print(f"  Answer length: {len(result['answer'])} characters")
                    if result["sources"]:
                        print(f"  Sources: {len(result['sources'])}")

            return True
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Could not connect to ALP API")
        print("Make sure the API server is running on http://localhost:8000")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False


if __name__ == "__main__":
    success = test_batch_chat()
    sys.exit(0 if success else 1)
