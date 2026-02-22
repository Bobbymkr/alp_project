import sys
import asyncio
import argparse
from pathlib import Path

from src.ingestion.pipeline import create_pipeline
from src.core.config_handler import ConfigHandler
from src.core.logging_utils import setup_logger

async def main():
    parser = argparse.ArgumentParser(description="Ingest a document into the ALP Knowledge Graph on Colab")
    parser.add_argument("file_path", help="Path to the PDF document to ingest")
    args = parser.parse_args()

    file_path = Path(args.file_path)
    if not file_path.exists():
        print(f"[ERROR] File not found: {file_path}")
        sys.exit(1)

    print(f"\n[INFO] Starting ingestion for: {file_path.name}")
    print("[INFO] This will use the free Colab T4 GPU to run Ollama and generate the Knowledge Graph...\n")

    logger = setup_logger()
    config = ConfigHandler("config.colab.yaml").config
    
    # Initialize the entire backend pipeline
    pipeline = create_pipeline(config, logger)
    pipeline.chromadb_manager.initialize_collection()
    
    # Process the file
    result = await pipeline.process_file(str(file_path))
    
    if result.success:
        print(f"\n[SUCCESS] Document completely ingested!")
        print(f" - Facts Extracted: {result.extracted_items_count}")
        print(f" - Vector Chunks: {result.chunks_generated}")
    else:
        print(f"\n[FAIL] Ingestion failed: {result.error_message}")

if __name__ == "__main__":
    asyncio.run(main())
