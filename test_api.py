#!/usr/bin/env python3
"""
Test script to start the ALP API server and test basic functionality.
"""

import os
import subprocess
import sys
import time

import requests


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
        time.sleep(5)

        # Test endpoints
        endpoints = [
            ("http://localhost:8000/", "Root endpoint"),
            ("http://localhost:8000/health", "Health check"),
            ("http://localhost:8000/docs", "API documentation"),
        ]

        for url, description in endpoints:
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    print(f"✓ {description}: OK (status {response.status_code})")
                else:
                    print(f"✗ {description}: Failed (status {response.status_code})")
            except requests.exceptions.RequestException as e:
                print(f"✗ {description}: Error - {e}")

        # Test with API key
        print("\nTesting authenticated endpoint...")
        try:
            headers = {"X-API-Key": "sk-alp-prod-20250120"}  # From config.yaml
            response = requests.get(
                "http://localhost:8000/status", headers=headers, timeout=10
            )
            if response.status_code == 200:
                print("✓ Authenticated endpoint: OK")
                print(f"Response: {response.json()}")
            else:
                print(
                    f"✗ Authenticated endpoint: Failed (status {response.status_code})"
                )
        except requests.exceptions.RequestException as e:
            print(f"✗ Authenticated endpoint: Error - {e}")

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
