# Week 5 Server README ✅

Short, safe, step-by-step instructions to run the Week 5 ingest + audit workflow on the A100 server and retrieve the results.

---

## 🔧 Purpose
Run ALP's heavy compute tasks (ingest, quiz generation & answering) on a remote A100 server, then bring the resulting `chroma_db` back to your laptop.

## ✅ Prerequisites
- SSH access to the A100 server (user@a100.example.edu)
- Python 3.10+ on the server
- Sufficient disk space for PDFs and ChromaDB
- If you want GPU acceleration for the LLM/PyTorch, ensure the server has CUDA and appropriate NVIDIA drivers

---

## 1) Upload payload to server
Example: you created `week5_payload.zip` locally in `alp_project/`.

- scp (simple):

  scp week5_payload.zip your_user@a100.example.edu:/home/your_user/

- rsync (recommended - resumable):

  rsync -avP week5_payload.zip your_user@a100.example.edu:/home/your_user/

Notes:
- Upload into a workspace directory you control (e.g., `/home/your_user/`).
- Don't upload absolute paths — the zip contains relative paths.

---

## 2) Prepare server environment (one-time)
SSH to server:

  ssh your_user@a100.example.edu
  cd /home/your_user/
  unzip week5_payload.zip   # or tar -xf week5_payload.zip
  cd alp_project

Create and activate venv:

  python -m venv venv
  source venv/bin/activate

Install dependencies (optional automated step available):

  pip install --upgrade pip
  pip install -r requirements.txt

Notes about PyTorch/GPU:
- If you need CUDA-accelerated PyTorch, install the correct wheel for your CUDA version, for example (CUDA 11.8):

  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

- After installing, verify GPU availability:

  python -c "import torch; print('CUDA available:', torch.cuda.is_available())"

---

## 3) Headless run (ingest, audit, package DB)
We added a server wrapper: `scripts/week5_server_runner.sh` and a headless runner: `scripts/run_week5_ingest.py`.

Make the shell script executable (first time):

  chmod +x scripts/week5_server_runner.sh

Example runs:

- Install deps only:
  ./scripts/week5_server_runner.sh --install-deps

- Ingest PDFs only:
  ./scripts/week5_server_runner.sh --ingest

- Ingest + Audit + Package ChromaDB (recommended):
  ./scripts/week5_server_runner.sh --ingest --audit --package-db --tag a100_run --out-dir /home/your_user/outputs

- Ingest + cleanup uploaded PDFs after successful ingest:
  ./scripts/week5_server_runner.sh --ingest --package-db --cleanup

- Dry-run (verify prerequisites only, exits without ingest):
  ./scripts/week5_server_runner.sh --dry-run

Notes:
- Add `--force` if you want to proceed even when no PDFs are detected.
- `--package-db` creates a tar.gz of `data/chroma_db` and prints its path on completion.

---

## 4) Download results (from server to laptop)
After the run, download the packaged DB (example):

  scp your_user@a100.example.edu:/home/your_user/alp_project/chroma_db_*.tar.gz ./

To download the full `data/chroma_db/` folder (rsync recommended):

  rsync -avP your_user@a100.example.edu:/home/your_user/alp_project/data/chroma_db/ ./alp_project/data/chroma_db/

Download logs (optional):

  scp your_user@a100.example.edu:/home/your_user/alp_project/logs/audit_report.txt ./alp_project/logs/
  scp your_user@a100.example.edu:/home/your_user/alp_project/logs/alp.log ./alp_project/logs/

---

## 5) Verification checklist (on your laptop)
- [ ] Confirm `alp_project/data/chroma_db` modification date is today and size increased.
- [ ] Open `alp_project/logs/audit_report.txt` or `logs/alp.log` and verify entries such as `Audit Score: [X]/3` or logged audit lines.
- [ ] Ensure ingestion results have `SUCCESS` messages in logs and `Ingestion complete` summary.

---

## 6) Cleanup on server (important for privacy)
- Delete uploaded PDFs:

  rm /path/to/alp_project/data/new_books/*.pdf

- Delete the uploaded zip:

  rm /path/to/week5_payload.zip

- Optionally remove the packaged DB and chroma_db after you confirmed local copy:

  rm /path/to/alp_project/chroma_db_*.tar.gz
  rm -rf /path/to/alp_project/data/chroma_db

Be conservative: keep a short-lived backup on the server if you want, but remove it when done.

---

## 7) Troubleshooting tips
- If `pip install -r requirements.txt` fails, capture the error and check versions (notably `transformers`, `torch`, `chromadb`).
- If LLM model loading fails, check GPU memory and `transformers` compatibility.
- If ingestion reports no PDFs found, verify files are in `data/new_books/` and have `.pdf` extension.

---

## 8) Quick vulnerability checklist
- [ ] Did you download `data/chroma_db/` to your laptop? (Avoid the "ghost" DB)
- [ ] Did you verify pip installs completed without errors (version mismatch)?
- [ ] Did you delete uploaded PDFs and the zip from the A100? (Avoid data leak)
- [ ] Did you avoid zipping absolute paths (avoid nested folders)?

---

If you'd like, I can:
- Provide exact SCP/rsync commands tailored to your A100 hostname & target path, or
- Add an automated script to run the full workflow and upload the packaged DB back to your laptop (requires SSH key-based automation).

Automated upload option (server-side):
- The server wrapper now supports an optional upload step. You can pass `--upload-to user@host:/dest/path` to `scripts/week5_server_runner.sh` and it will transfer the packaged DB to the provided destination after packaging completes.
- For example:

  ./scripts/week5_server_runner.sh --ingest --package-db --upload-to your_user@your_laptop:/home/your_user/downloads --upload-key /home/your_user/.ssh/id_rsa

- The upload supports `scp` (default) and `rsync` (safer for large transfers) via `--upload-method rsync`.
- Note: SSH key-based auth is required for unattended operation (`--upload-key` is optional if you have the key loaded in your ssh-agent).

Safety checks & prompts:
- By default, the runner will verify the upload destination is reachable via SSH before starting the heavy ingest (unless `--no-verify` is supplied). If verification fails, the script will prompt you to abort or continue.
- Use `--prompt-upload` if you want an explicit confirmation prompt even when the destination is reachable.

Examples:
- Verify destination and run (default behavior):
  ./scripts/week5_server_runner.sh --ingest --package-db --upload-to your_user@your_laptop:/home/your_user/downloads

- Skip verification (non-interactive runs):
  ./scripts/week5_server_runner.sh --ingest --package-db --upload-to your_user@your_laptop:/home/your_user/downloads --no-verify

- Force an explicit confirmation prompt before running:
  ./scripts/week5_server_runner.sh --ingest --package-db --upload-to your_user@your_laptop:/home/your_user/downloads --prompt-upload

If you want tailored commands, share the A100 host and destination path and I’ll generate them.

---

## 🧪 CI Integration — Exit Codes

Use the runner in CI by first running a `--dry-run` to validate prerequisites, then running the full pipeline. The runner uses these CI-friendly exit codes for automation checks:

- **0** — Success (operation completed or dry-run succeeded)
- **1** — General failure (unexpected error or user-aborted operation)
- **2** — Missing dependencies (dry-run detected required Python packages are missing)
- **3** — No PDFs found (no files in `data/new_books/` and `--force` not provided)
- **4** — Packaging failed (requested `--package-db` but no packaged artifact was produced)
- **5** — Upload failed (packaged file present but upload to `--upload-to` failed)

Best practices for CI:
- Run `./scripts/week5_server_runner.sh --dry-run` as the first step and assert exit code `0`.
- If `--package-db` is used in CI, grep the CI output for the marker `PACKAGED_PATH: ` to locate the artifact path.
- For non-interactive CI, pass `--no-verify` to skip SSH reachability checks.

Example CI job snippet:

  - name: Verify prerequisites
    run: ./scripts/week5_server_runner.sh --dry-run --no-verify

  - name: Run Week 5 Audit
    run: ./scripts/week5_server_runner.sh --ingest --audit --package-db --upload-to user@ci-host:/ci/artifacts --upload-key /home/ci/.ssh/id_rsa --no-verify

---

