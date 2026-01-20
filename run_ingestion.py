import sys
import os

# Add src to path
sys.path.insert(0, "src")


def ingest_documents():
    """Ingest PDF documents into ALP."""
    print("=" * 60)
    print("ALP DOCUMENT INGESTION")
    print("=" * 60)

    try:
        # Initialize components
        from src.utils import load_config, setup_logging_advanced
        from src.ingest import IngestionOrchestrator

        config = load_config()
        logger = setup_logging_advanced(config)

        # Initialize ingestion orchestrator
        orchestrator = IngestionOrchestrator(config, logger)

        # Process documents
        print("Starting document ingestion...")
        result = orchestrator.process_directory()

        print("\n" + "=" * 60)
        print("INGESTION RESULTS")
        print("=" * 60)
        print(f"Files processed: {result.files_processed}")
        print(f"Chunks created: {result.chunks_created}")
        print(f"Files failed: {len(result.failed_files)}")

        if result.failed_files:
            print("\nFailed files:")
            for failed_file in result.failed_files:
                print(f"  - {failed_file}")

        print(f"\nTime taken: {result.processing_time:.2f} seconds")
        print(f"Success rate: {result.success_rate:.1%}")

        if result.success:
            print("\n[SUCCESS] Ingestion completed successfully!")
            return True
        else:
            print("\n[PARTIAL] Ingestion completed with some errors.")
            return True  # Still return True as partial success

    except Exception as e:
        print(f"\n[FAIL] Ingestion failed: {e}")
        return False


if __name__ == "__main__":
    success = ingest_documents()
    sys.exit(0 if success else 1)
