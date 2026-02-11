#!/usr/bin/env python3
"""
Start ALP API Server
"""

import argparse
import os
import sys

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start ALP API Server")
    parser.add_argument("--port", type=int, default=8000, help="Port to run the server on")
    args = parser.parse_args()

    import uvicorn

    print("\n" + "=" * 60)
    print("ALP WEB API SERVER")
    print("=" * 60)
    print(f"\nStarting server on http://0.0.0.0:{args.port}")
    print(f"API Documentation: http://localhost:{args.port}/docs")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run("api.app:app", host="0.0.0.0", port=args.port, log_level="info")
