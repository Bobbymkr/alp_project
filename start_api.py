import sys
import os
import uvicorn

def main():
    """Entry point for the alp-api script."""
    print("Starting ALP API Server...")
    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, log_level="info")

if __name__ == "__main__":
    sys.exit(main())
