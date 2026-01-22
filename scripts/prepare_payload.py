"""prepare_payload.py
Utility for creating the payload zip for GPU processing.
Usage (simple):
    python prepare_payload.py --project-root . --output dist/payload.zip --fail-if-chroma

This script will:
 - Ensure `.env` is not present or is empty (otherwise exit non-zero).
 - Zip `src/`, `data/new_books/`, `config.yaml`, `requirements.txt`.
 - Report whether `chroma_db` was included.

It exposes `create_payload(project_root, output_path, fail_if_chroma)` for tests.
"""

import argparse
import sys
import zipfile
from pathlib import Path
from typing import Tuple

DEFAULT_INCLUDES = ["src", "data/new_books", "config.yaml", "requirements.txt"]


def check_env_file(project_root: Path) -> Tuple[bool, str]:
    env_path = project_root / ".env"
    if not env_path.exists():
        return True, "No .env file present"
    try:
        size = env_path.stat().st_size
    except Exception as e:
        return False, f"Could not stat .env: {e}"
    if size == 0:
        return True, ".env exists but is empty"
    return (
        False,
        ".env file exists and is non-empty; remove or empty it before proceeding",
    )


def create_payload(
    project_root: Path, output_path: Path, fail_if_chroma: bool = True
) -> Tuple[Path, bool]:
    project_root = project_root.resolve()
    ok, msg = check_env_file(project_root)
    if not ok:
        raise RuntimeError(msg)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Quick check: do we have a data/chroma_db directory anywhere in project? If so, flag it.
    found_chroma = (project_root / "data" / "chroma_db").exists()

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for inc in DEFAULT_INCLUDES:
            p = project_root / inc
            if not p.exists():
                # Missing pieces are allowed but warned
                print(f"Warning: {inc} not found; skipping")
                continue
            if p.is_file():
                zf.write(p, arcname=str(p.relative_to(project_root)))
            else:
                for file in p.rglob("*"):
                    if file.is_file():
                        rel = file.relative_to(project_root)
                        zf.write(file, arcname=str(rel))
                        if "chroma_db" in str(rel):
                            found_chroma = True
    if found_chroma and fail_if_chroma:
        raise RuntimeError(
            "chroma_db found in project (or included in payload); aborting as requested"
        )
    return output_path, found_chroma


def main():
    parser = argparse.ArgumentParser(
        description="Create a payload zip for remote GPU runs"
    )
    parser.add_argument(
        "--project-root", type=str, default=".", help="Path to project root"
    )
    parser.add_argument(
        "--output", type=str, default="dist/payload.zip", help="Output zip path"
    )
    parser.add_argument(
        "--no-fail-on-chroma",
        action="store_true",
        help="Do not fail if chroma_db is found (warning only)",
    )
    args = parser.parse_args()
    try:
        out, chroma = create_payload(
            Path(args.project_root),
            Path(args.output),
            fail_if_chroma=not args.no_fail_on_chroma,
        )
        print(f"Payload written to: {out}")
        print(f"chroma_db found: {chroma}")
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
