"""Small CLI to run protocol steps locally.
Usage examples:
  python run_protocol.py --mode LOCAL
  python run_protocol.py --mode GPU --confirm

GPU mode requires explicit confirmation and an environment variable or --confirm flag.
"""

import argparse
import os
import sys
from pathlib import Path

from alp_project.scripts.prepare_payload import create_payload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["LOCAL", "GPU"], required=True)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--output", default="dist/payload.zip")
    parser.add_argument(
        "--confirm", action="store_true", help="Confirm you are allowed to run GPU mode"
    )
    args = parser.parse_args()

    if args.mode == "LOCAL":
        print("EXECUTION MODE: LOCAL - run `python main.py` as needed")
        sys.exit(0)

    # GPU mode protections
    if not args.confirm and os.getenv("GPU_ALLOWED", "0") != "1":
        print("GPU mode blocked: set GPU_ALLOWED=1 or pass --confirm to proceed")
        sys.exit(3)

    # Run the payload creation step (Phase 1)
    print("Preparing payload...")
    try:
        out, chroma = create_payload(Path(args.project_root), Path(args.output))
        print(f"Payload ready at {out}; chroma_db present: {chroma}")
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(4)

    print(
        "Follow Phases 2-5 of the Privacy Shuttles manually or via documented scripts."
    )


if __name__ == "__main__":
    main()
