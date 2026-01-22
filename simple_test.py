#!/usr/bin/env python3
"""
Simple test to check API connectivity.
"""

import subprocess
import time
import requests
import sys
import os


def test_api():
    """Start API server and test endpoints."""

    # Change to project directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("Starting ALP API server...")

    # Start the server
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
            "info",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        # Wait for server to start
        print("Waiting for server to start...")
        time.sleep(8)

        # Test basic endpoints
        print("\nTesting endpoints:")

        # Test root
        try:
            response = requests.get("http://localhost:8000/", timeout=5)
            if response.status_code == 200:
                print("Root endpoint: OK")
            else:
                print(f"Root endpoint: Status {response.status_code}")
        except Exception as e:
            print(f"Root endpoint: Error - {e}")

        # Test health
        try:
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("Health endpoint: OK")
            else:
                print(f"Health endpoint: Status {response.status_code}")
        except Exception as e:
            print(f"Health endpoint: Error - {e}")

        # Test with API key
        print("\nTesting authenticated endpoint...")
        try:
            headers = {"X-API-Key": "sk-alp-prod-20250120"}
            response = requests.get(
                "http://localhost:8000/status", headers=headers, timeout=5
            )
            if response.status_code == 200:
                print("Authenticated endpoint: OK")
                print(f"Status: {response.json().get('status', 'Unknown')}")
            else:
                print(f"Authenticated endpoint: Status {response.status_code}")
        except Exception as e:
            print(f"Authenticated endpoint: Error - {e}")

        print(f"\nAPI should be accessible at: http://localhost:8000")
        print(f"API documentation: http://localhost:8000/docs")

    except KeyboardInterrupt:
        print("\nTest interrupted by user")
    finally:
        # Stop the server
        print("\nStopping server...")
        server_process.terminate()
        server_process.wait()
        print("Server stopped.")


if __name__ == "__main__":
    test_api()
