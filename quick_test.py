#!/usr/bin/env python3
"""
Quick API startup test.
"""

import subprocess
import time
import requests
import sys
import os


def quick_test():
    """Quick test to verify API starts and responds."""

    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("Starting ALP API server...")

    # Start server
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
            "warning",
        ]
    )

    try:
        # Wait for startup
        time.sleep(10)

        # Test endpoints
        tests = [
            ("Health", "http://localhost:8000/health", None),
            ("Root", "http://localhost:8000/", None),
            (
                "Status",
                "http://localhost:8000/status",
                {"X-API-Key": "sk-alp-prod-20250120"},
            ),
        ]

        for name, url, headers in tests:
            try:
                response = requests.get(url, headers=headers, timeout=5)
                status = (
                    "OK"
                    if response.status_code == 200
                    else f"FAIL ({response.status_code})"
                )
                print(f"{name} endpoint: {status}")
            except Exception as e:
                print(f"{name} endpoint: ERROR - {e}")

        print(f"\nAPI ACCESS URLS:")
        print(f"Main API:        http://localhost:8000/")
        print(f"Documentation:    http://localhost:8000/docs")
        print(f"Health Check:     http://localhost:8000/health")
        print(f"\nServer is running! Open these URLs in your browser.")
        print("Press Ctrl+C to stop the server.")

        # Keep server running
        server_process.wait()

    except KeyboardInterrupt:
        print("\nStopping server...")
        server_process.terminate()
        server_process.wait()
        print("Server stopped.")


if __name__ == "__main__":
    quick_test()
