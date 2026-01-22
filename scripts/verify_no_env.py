"""verify_no_env.py -- simple check that .env is empty or missing
Returns exit 0 on pass, 2 on failure.
"""

import sys
from pathlib import Path


def verify(project_root: Path) -> bool:
    env = project_root / ".env"
    if not env.exists():
        print("PASS: .env not present")
        return True
    if env.stat().st_size == 0:
        print("PASS: .env present but empty")
        return True
    print("FAIL: .env present and non-empty; remove or empty it before proceeding")
    return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=str, default=".")
    args = parser.parse_args()
    ok = verify(Path(args.project_root))
    if not ok:
        sys.exit(2)
