#!/usr/bin/env python3
"""
Test API with proper startup delay and error checking.
"""

import subprocess
import time
import requests
import sys
import os


def test_api_properly():
    """Start API server and test after proper initialization."""

    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("Starting ALP API server...")

    # Start server in background (detached)
    server_process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "api.app:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--log-level",
            "warning",  # Reduce noise
        ]
    )

    try:
        # Wait longer for full initialization
        print("Waiting for server to fully initialize (15 seconds)...")
        time.sleep(15)

        # Test endpoints
        print("\nTesting API endpoints:")

        # Test health first
        try:
            response = requests.get("http://localhost:8000/health", timeout=10)
            print(f"Health endpoint: Status {response.status_code}")
            if response.status_code == 200:
                print(f"Response: {response.json()}")
        except Exception as e:
            print(f"Health endpoint error: {e}")

        # Test root
        try:
            response = requests.get("http://localhost:8000/", timeout=10)
            print(f"Root endpoint: Status {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"API version: {data.get('version', 'Unknown')}")
        except Exception as e:
            print(f"Root endpoint error: {e}")

        # Test docs
        try:
            response = requests.get("http://localhost:8000/docs", timeout=10)
            print(f"Docs endpoint: Status {response.status_code}")
        except Exception as e:
            print(f"Docs endpoint error: {e}")

        # Test authenticated endpoint
        print("\nTesting with API key...")
        try:
            headers = {"X-API-Key": "sk-alp-prod-20250120"}
            response = requests.get(
                "http://localhost:8000/status", headers=headers, timeout=30
            )
            print(f"Status endpoint: Status {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"System status: {data.get('status', 'Unknown')}")
                print(f"Model: {data.get('model', 'Unknown')}")
                print(f"Document count: {data.get('document_count', 0)}")
            elif response.status_code == 401:
                print("API key authentication failed")
            else:
                print(f"Error: {response.text[:200]}")
        except Exception as e:
            print(f"Status endpoint error: {e}")

        print(f"\n" + "=" * 50)
        print("API ACCESS INFORMATION:")
        print("=" * 50)
        print(f"API Root:        http://localhost:8000/")
        print(f"Health Check:    http://localhost:8000/health")
        print(f"Documentation:   http://localhost:8000/docs")
        print(f"Interactive UI:  http://localhost:8000/redoc")
        print(f"\nYou can now access these URLs in your browser!")
        print("Press Ctrl+C here to stop the server when done.")

        # Keep running until user stops it
        server_process.wait()

    except KeyboardInterrupt:
        print("\nStopping server...")
        server_process.terminate()
        server_process.wait()
        print("Server stopped.")
    except Exception as e:
        print(f"\nError during test: {e}")
        server_process.terminate()
        server_process.wait()


if __name__ == "__main__":
    test_api_properly()
