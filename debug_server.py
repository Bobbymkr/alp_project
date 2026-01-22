#!/usr/bin/env python3
"""
Start API server and show logs to diagnose 500 errors.
"""

import subprocess
import time
import sys
import os


def start_server_with_logs():
    """Start server and show detailed logs."""

    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("Starting ALP API server with detailed logs...")

    # Start the server with real-time output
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
            "debug",
            "--reload",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        universal_newlines=True,
    )

    try:
        # Wait for startup and show logs
        print("Server starting... (will show logs for 15 seconds)")
        start_time = time.time()

        while time.time() - start_time < 15:
            line = server_process.stdout.readline()
            if line:
                print(line.strip())
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        print("\nStopping server...")
        server_process.terminate()
        server_process.wait()


if __name__ == "__main__":
    start_server_with_logs()
