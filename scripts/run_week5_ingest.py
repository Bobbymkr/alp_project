#!/usr/bin/env python3
"""
Run Week 5 ingestion + optional audit on a headless server (A100).
Usage examples:
  python scripts/run_week5_ingest.py --ingest --audit --package-db
  python scripts/run_week5_ingest.py --ingest --pdf-dir data/new_books
"""

import argparse
import os
import shutil
import sys
from datetime import datetime

# Add project root to path so we can import src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.audit import verify_document
from src.ingest import IngestionOrchestrator
from src.utils import (
    calculate_file_hash,
    ensure_directories_exist,
    load_config,
    setup_logging_advanced,
)


def setup_logger(config):
    logger = setup_logging_advanced(config)
    return logger


def package_chroma_db(persist_dir: str, out_dir: str = ".", tag: str = "") -> str:
    """Create a tar.gz archive of the ChromaDB folder and return the archive path."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"chroma_db_{tag}_{timestamp}" if tag else f"chroma_db_{timestamp}"
    archive_path = os.path.join(out_dir, base_name)

    # shutil.make_archive will append .tar.gz when format='gztar'
    shutil.make_archive(archive_path, "gztar", root_dir=persist_dir)
    return archive_path + ".tar.gz"


def main():
    parser = argparse.ArgumentParser(
        description="Headless Week 5 Ingest + Audit Runner"
    )
    parser.add_argument("--ingest", action="store_true", help="Run ingestion pipeline")
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Run audit (quiz generation & answering) for ingested docs",
    )
    parser.add_argument(
        "--package-db",
        action="store_true",
        help="Package data/chroma_db into tar.gz for download",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Delete uploaded PDFs after successful ingestion (use with caution)",
    )
    parser.add_argument(
        "--pdf-dir",
        default=None,
        help="Path to new_books directory (defaults to config value)",
    )
    parser.add_argument(
        "--out-dir", default=".", help="Directory where packaged DB will be written"
    )
    parser.add_argument(
        "--tag", default="", help="Optional tag to add to packaged DB filename"
    )
    parser.add_argument(
        "--force", action="store_true", help="Force run even if no PDFs are present"
    )

    args = parser.parse_args()

    # Load config
    try:
        config = load_config()
    except Exception as e:
        print(f"Error loading config.yaml: {e}")
        sys.exit(1)

    logger = setup_logger(config)
    ensure_directories_exist(config)

    # Determine new_books directory
    paths = config.get("paths", {})
    new_books_dir = args.pdf_dir or paths.get("new_books_dir", "data/new_books")
    chroma_db_dir = paths.get("chroma_db_dir", "data/chroma_db")

    if args.ingest:
        logger.info(f"Starting ingestion run (pdf dir: {new_books_dir})")

        if not os.path.exists(new_books_dir):
            logger.error(f"New books directory not found: {new_books_dir}")
            sys.exit(1)

        pdf_files = [
            os.path.join(new_books_dir, f)
            for f in os.listdir(new_books_dir)
            if f.lower().endswith(".pdf")
        ]

        if not pdf_files:
            if args.force:
                logger.warning(
                    "No PDFs found in new_books directory, continuing due to --force"
                )
            else:
                logger.error(
                    "No PDFs found in new_books directory. Aborting ingestion."
                )
                sys.exit(0)

        orchestrator = IngestionOrchestrator(config, logger)

        success_hashes = []
        failure_count = 0

        for pdf in pdf_files:
            logger.info(f"Processing: {pdf}")
            try:
                result = orchestrator.process_single_file(pdf)
                if result.success:
                    logger.info(
                        f"Success: {pdf} - chunks: {result.chunks_created} - time: {result.processing_time:.2f}s"
                    )
                    # Calculate file hash to be used for audit if needed
                    try:
                        fh = calculate_file_hash(pdf)
                        success_hashes.append(fh)
                    except Exception as e:
                        logger.warning(f"Could not calculate hash for {pdf}: {e}")
                else:
                    logger.warning(f"Failed: {pdf} - {result.error_message}")
                    failure_count += 1
            except Exception as e:
                logger.error(f"Unexpected error processing {pdf}: {e}")
                failure_count += 1

        logger.info(
            f"Ingestion complete. Success: {len(success_hashes)}  Failures: {failure_count}"
        )

        # Optionally delete processed PDFs if cleanup requested and successful
        if args.cleanup and failure_count == 0:
            logger.info("Cleanup enabled - removing uploaded PDFs from server")
            for pdf in pdf_files:
                try:
                    os.remove(pdf)
                except Exception as e:
                    logger.warning(f"Failed to remove {pdf}: {e}")

    # Run audit for each successful file
    if args.audit:
        if not success_hashes:
            logger.warning(
                "No successful ingestion hashes found - attempting to run audits on all files in ChromaDB (may be slow)"
            )
            # Try to find file hashes via processing history or metadata - fallback: skip
            logger.error(
                "No file hashes available to run audit. Run ingestion first or provide hashes."
            )
        else:
            logger.info(f"Running audit for {len(success_hashes)} documents")
            for fh in success_hashes:
                try:
                    result = verify_document(fh, config, logger)
                    logger.info(
                        f"Audit result for {fh[:16]}...: {result.get('score')}/{result.get('total_questions')} - {result.get('status')}"
                    )
                except Exception as e:
                    logger.error(f"Audit failed for {fh[:16]}...: {e}")

    packaged_path = None
    if args.package_db:
        if not os.path.exists(chroma_db_dir):
            logger.error(
                f"ChromaDB directory not found: {chroma_db_dir}. Nothing to package."
            )
        else:
            try:
                packaged_path = package_chroma_db(
                    chroma_db_dir, out_dir=args.out_dir, tag=args.tag
                )
                logger.info(f"Packaged ChromaDB: {packaged_path}")
            except Exception as e:
                logger.error(f"Failed to package chroma_db: {e}")

    logger.info("Week 5 runner finished")

    if packaged_path:
        # Print an unambiguous marker so the server wrapper can detect the packaged path
        print(f"PACKAGED_PATH: {packaged_path}")


if __name__ == "__main__":
    main()
