#!/usr/bin/env bash
# Upload a packaged chroma_db tar.gz to a remote destination using scp or rsync.
# Requires SSH key-based authentication for unattended operation.
# Usage:
#   ./scripts/upload_packaged_db.sh --file /path/to/chroma_db_20260106_120000.tar.gz --dest user@host:/remote/path --key /home/user/.ssh/id_rsa
# The --key argument is optional if the SSH key is already loaded into ssh-agent.
set -euo pipefail

usage() {
  cat <<EOF
Usage: $0 --file <file> --dest <user@host:/path> [--key <private_key>] [--method scp|rsync]

Options:
  --file       Path to the packaged DB tar.gz file (required)
  --dest       Remote destination (user@host:/path) (required)
  --key        SSH private key to use for authentication (optional)
  --method     Transfer method: scp (default) or rsync
EOF
}

FILE=""
DEST=""
KEY=""
METHOD="scp"

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --file)
      FILE="$2"; shift 2;;
    --dest)
      DEST="$2"; shift 2;;
    --key)
      KEY="$2"; shift 2;;
    --method)
      METHOD="$2"; shift 2;;
    -h|--help)
      usage; exit 0;;
    *)
      echo "Unknown arg: $1"; usage; exit 1;;
  esac
done

if [[ -z "$FILE" || -z "$DEST" ]]; then
  echo "--file and --dest are required"; usage; exit 1
fi

if [[ ! -f "$FILE" ]]; then
  echo "File not found: $FILE"; exit 1
fi

echo "Preparing to upload $FILE to $DEST using $METHOD"

SSH_OPTS=()
if [[ -n "$KEY" ]]; then
  SSH_OPTS+=( -i "$KEY" )
  echo "Using SSH key: $KEY"
fi

if [[ "$METHOD" == "scp" ]]; then
  # Use scp for a simple copy
  if [[ -n "$KEY" ]]; then
    scp -o StrictHostKeyChecking=accept-new -i "$KEY" "$FILE" "$DEST"
  else
    scp -o StrictHostKeyChecking=accept-new "$FILE" "$DEST"
  fi
elif [[ "$METHOD" == "rsync" ]]; then
  # Use rsync over SSH (preserves partial transfers, resumes well)
  if [[ -n "$KEY" ]]; then
    rsync -avP -e "ssh -o StrictHostKeyChecking=accept-new -i $KEY" "$FILE" "$DEST"
  else
    rsync -avP -e "ssh -o StrictHostKeyChecking=accept-new" "$FILE" "$DEST"
  fi
else
  echo "Unknown method: $METHOD"; exit 1
fi

if [[ $? -eq 0 ]]; then
  echo "Upload completed successfully"
else
  echo "Upload failed"; exit 1
fi
