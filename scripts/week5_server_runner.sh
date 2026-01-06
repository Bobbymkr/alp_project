#!/usr/bin/env bash
# Shell wrapper to run the Week 5 ingestion workflow on the server (A100)
# Usage: ./scripts/week5_server_runner.sh [--install-deps] [--ingest] [--audit] [--package-db] [--cleanup]
# Example: ./scripts/week5_server_runner.sh --install-deps --ingest --audit --package-db
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="${SCRIPT_DIR}/.."
cd "${ROOT_DIR}"

INSTALL_DEPS=false
INGEST=false
AUDIT=false
PACKAGE_DB=false
CLEANUP=false
FORCE=false
DRY_RUN=false
OUT_DIR='.'
TAG='a100_run'
UPLOAD_TO=''
UPLOAD_KEY=''
UPLOAD_METHOD='scp'  # or rsync
# Verification / prompts defaults
VERIFY_DEST=true
PROMPT_UPLOAD=false

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --install-deps)
      INSTALL_DEPS=true; shift;;
    --ingest)
      INGEST=true; shift;;
    --audit)
      AUDIT=true; shift;;
    --package-db)
      PACKAGE_DB=true; shift;;
    --cleanup)
      CLEANUP=true; shift;;
    --force)
      FORCE=true; shift;;
    --out-dir)
      OUT_DIR="$2"; shift 2;;
    --tag)
      TAG="$2"; shift 2;;
    --upload-to)
      UPLOAD_TO="$2"; shift 2;;
    --upload-key)
      UPLOAD_KEY="$2"; shift 2;;
    --upload-method)
      UPLOAD_METHOD="$2"; shift 2;;
    --no-verify)
      VERIFY_DEST=false; shift;;
    --prompt-upload)
      PROMPT_UPLOAD=true; shift;;
    *)
      echo "Unknown argument: $1"; exit 1;;
  esac
done

# Create venv if missing
if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python -m venv venv
fi

# Activate
# Use POSIX source for Linux
source venv/bin/activate

if [ "$INSTALL_DEPS" = true ]; then
  echo "Installing requirements..."
  pip install --upgrade pip
  pip install -r requirements.txt
  echo "Dependencies installed (check logs above for errors)."
fi

# Build args for python runner
ARGS=()
if [ "$INGEST" = true ]; then ARGS+=(--ingest); fi
if [ "$AUDIT" = true ]; then ARGS+=(--audit); fi
if [ "$PACKAGE_DB" = true ]; then ARGS+=(--package-db); fi
if [ "$CLEANUP" = true ]; then ARGS+=(--cleanup); fi
if [ "$FORCE" = true ]; then ARGS+=(--force); fi
if [ -n "$OUT_DIR" ]; then ARGS+=(--out-dir "$OUT_DIR"); fi
if [ -n "$TAG" ]; then ARGS+=(--tag "$TAG"); fi

# Verify upload destination (if requested) BEFORE running the heavy ingest
if [[ -n "$UPLOAD_TO" && "$VERIFY_DEST" = true ]]; then
  echo "Verifying upload destination: $UPLOAD_TO"
  # Extract user@host portion before the first ':'
  DEST_HOST="$(echo "$UPLOAD_TO" | awk -F':' '{print $1}')"
  echo "Testing SSH reachability to $DEST_HOST ..."

  SSH_CMD=(ssh -o BatchMode=yes -o ConnectTimeout=5)
  if [[ -n "$UPLOAD_KEY" ]]; then
    SSH_CMD+=( -i "$UPLOAD_KEY" )
  fi

  if "${SSH_CMD[@]}" "$DEST_HOST" "echo OK" >/dev/null 2>&1; then
    echo "Destination reachable: $DEST_HOST"
    if [[ "$PROMPT_UPLOAD" = true ]]; then
      read -p "Destination reachable. Confirm you want to proceed with ingest and upload to $UPLOAD_TO? (y/N): " ans
      case "$ans" in
        y|Y) echo "Confirmed. Continuing...";;
        *) echo "Upload will be disabled by user choice."; UPLOAD_TO='';;
      esac
    fi
  else
    echo "Warning: Destination $DEST_HOST not reachable via SSH."
    read -p "Proceed with ingest despite unreachable upload destination? (y/N): " ans
    case "$ans" in
      y|Y) echo "Proceeding without confirmed upload.";;
      *) echo "Aborting as requested."; exit 1;;
    esac
  fi
fi

# Dry-run: verify prerequisites and exit without performing ingestion
if [[ "$DRY_RUN" = true ]]; then
  echo "Running dry-run: verifying prerequisites..."

  # Determine python executable (prefer virtualenv if present)
  if [[ -x "venv/bin/python" ]]; then
    VENV_PY="venv/bin/python"
  else
    VENV_PY="$(command -v python || true)"
  fi

  if [[ -z "$VENV_PY" ]]; then
    echo "Error: Python not found on PATH and no venv available."; exit 1
  fi

  echo "Using Python: $VENV_PY"

  echo -n "Checking required Python packages... "
  PKG_CHECK=$($VENV_PY - <<'PYCODE'
import importlib,sys
pkgs=['transformers','chromadb','torch','fitz','sentence_transformers']
missing=[p for p in pkgs if importlib.util.find_spec(p) is None]
if missing:
    print(','.join(missing))
    sys.exit(1)
else:
    print('')
    sys.exit(0)
PYCODE
)
  PKG_RC=$?
  if [[ $PKG_RC -ne 0 ]]; then
    echo "Missing packages: $PKG_CHECK"
    echo "Run with --install-deps to attempt installation or install missing packages manually.";
    # CI-friendly exit code for missing dependencies
    exit 2
  else
    echo "All required packages present."
  fi

  # Check torch CUDA availability (if torch present)
  TORCH_CHECK=$($VENV_PY - <<'PYCODE'
import importlib
if importlib.util.find_spec('torch') is not None:
    import torch
    print('CUDA' if torch.cuda.is_available() else 'NO-CUDA')
else:
    print('NO-TORCH')
PYCODE
)
  echo "Torch check: $TORCH_CHECK"

  # Check new_books directory
  NB_DIR="data/new_books"
  if [[ -d "$NB_DIR" ]]; then
    shopt -s nullglob
    files=($NB_DIR/*.pdf)
    COUNT=${#files[@]}
    if [[ $COUNT -eq 0 ]]; then
      if [[ "$FORCE" = true ]]; then
        echo "No PDFs found in $NB_DIR, but --force specified."
      else
        echo "No PDFs found in $NB_DIR. Use --force to ignore.";
        # CI-friendly exit code for no input PDFs
        exit 3
      fi
    else
      echo "Found $COUNT PDF(s) in $NB_DIR"
    fi
  else
    echo "Directory not found: $NB_DIR"; exit 1
  fi

  # If upload destination specified, verify reachability (unless verification disabled)
  if [[ -n "$UPLOAD_TO" && "$VERIFY_DEST" = true ]]; then
    DEST_HOST="$(echo "$UPLOAD_TO" | awk -F':' '{print $1}')"
    SSH_CMD=(ssh -o BatchMode=yes -o ConnectTimeout=5)
    if [[ -n "$UPLOAD_KEY" ]]; then SSH_CMD+=( -i "$UPLOAD_KEY" ); fi
    if "${SSH_CMD[@]}" "$DEST_HOST" "echo OK" >/dev/null 2>&1; then
      echo "Upload destination reachable: $DEST_HOST"
    else
      echo "Upload destination NOT reachable: $DEST_HOST"
      echo "Use --no-verify to skip, or ensure SSH access is configured.";
      exit 1
    fi
  fi

  echo "Dry run succeeded: prerequisites OK.";
  exit 0
fi

# Run the Python orchestrator and capture output to parse packaged path
TMP_LOG="/tmp/week5_run.out"
python scripts/run_week5_ingest.py "${ARGS[@]}" 2>&1 | tee "$TMP_LOG"

# Extract PACKAGED_PATH marker if present
PACKAGED=$(grep -m1 '^PACKAGED_PATH:' "$TMP_LOG" | awk -F': ' '{print $2}' || true)

if [[ -n "$PACKAGED" ]]; then
  echo "Packaged DB path detected: $PACKAGED"
else
  echo "No packaged DB detected (no --package-db requested or packaging failed)"
  # If user requested packaging, treat missing packaged artifact as packaging failure
  if [[ "$PACKAGE_DB" = true ]]; then
    echo "Packaging was requested but no packaged artifact was produced."
    exit 4
  fi
fi

# If user requested upload, attempt to send the packaged file back to provided destination
if [[ -n "$UPLOAD_TO" ]]; then
  if [[ -z "$PACKAGED" ]]; then
    echo "No packaged file available to upload. Aborting upload."; exit 1
  fi

  if [[ ! -f "$PACKAGED" ]]; then
    echo "Packaged file not found: $PACKAGED"; exit 1
  fi

  echo "Uploading $PACKAGED to $UPLOAD_TO using method $UPLOAD_METHOD"

  UPLOAD_CMD=("./scripts/upload_packaged_db.sh" --file "$PACKAGED" --dest "$UPLOAD_TO" --method "$UPLOAD_METHOD")
  if [[ -n "$UPLOAD_KEY" ]]; then
    UPLOAD_CMD+=(--key "$UPLOAD_KEY")
  fi

  # Run upload command
  if "${UPLOAD_CMD[@]}"; then
    echo "Upload completed successfully"
  else
    echo "Upload failed"; exit 5
  fi
fi

# Note: remove venv activation if you want persistent shell state
