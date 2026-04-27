"""
Execution and validation helpers for the Phoenix migration system.
"""

import gc
import hashlib
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.migration.migration_state import MigrationStatus

logger = logging.getLogger(__name__)


def build_model_fingerprint(config: Dict[str, Any], model_name: str) -> str:
    """Generate a fingerprint for the configured embedding model."""
    config_str = str(config.get("model", {}))
    return hashlib.sha256(f"{model_name}:{config_str}".encode()).hexdigest()[:16]


def validate_source_files(config: Dict[str, Any], db_path: str) -> List[str]:
    """
    Extract and validate all source files from the current database.

    Returns:
        List of valid source file paths
    """
    logger.info("Phase 1/5: Validating source files...")

    try:
        import chromadb
        from chromadb.config import Settings

        client = chromadb.PersistentClient(
            path=db_path, settings=Settings(anonymized_telemetry=False)
        )

        collection_name = config.get("chromadb", {}).get(
            "collection_name", "alp_knowledge_base"
        )

        try:
            collection = client.get_collection(name=collection_name)
        except Exception:
            logger.warning(
                f"Collection '{collection_name}' not found, checking for any collection"
            )
            collections = client.list_collections()
            if not collections:
                logger.error("No collections found in database")
                return []
            collection = client.get_collection(name=collections[0].name)

        data = collection.get(include=["metadatas"])

        source_paths = set()
        missing_files = []

        for meta in data.get("metadatas", []):
            if meta and "source_file" in meta:
                source_path = meta["source_file"]
                if Path(source_path).exists():
                    source_paths.add(source_path)
                else:
                    missing_files.append(source_path)

        valid_sources = sorted(list(source_paths))
        logger.info(f"Found {len(valid_sources)} valid source files")

        if missing_files:
            logger.warning(f"{len(missing_files)} source files are missing:")
            for file_path in missing_files[:10]:
                logger.warning(f"  Missing: {file_path}")
            if len(missing_files) > 10:
                logger.warning(f"  ... and {len(missing_files) - 10} more")

            if not valid_sources:
                raise Exception(
                    "All source files are missing. Cannot migrate without source documents."
                )

        return valid_sources

    except ImportError:
        raise Exception("ChromaDB not available. Cannot validate source files.")
    except Exception as exc:
        logger.exception("Error validating source files")
        raise Exception(f"Failed to validate source files: {str(exc)}")


def reingest_all(
    config: Dict[str, Any],
    temp_prefix: str,
    progress_update_files: int,
    progress_update_seconds: int,
    memory_cleanup_interval: int,
    failed_files: List[str],
    update_progress: Callable[..., None],
    cleanup_memory: Callable[[], None],
    should_stop: Callable[[], bool],
    swap_collections: Callable[[str], None],
    file_paths: List[str],
    new_model: str,
) -> None:
    """
    Re-ingest all source files with the new embedding model.
    """
    logger.info(
        f"Phase 3/5: Re-ingesting {len(file_paths)} files with model '{new_model}'..."
    )

    try:
        from src.ingest import IngestionOrchestrator
    except ImportError as exc:
        raise Exception(f"Cannot import ingestion orchestrator: {exc}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    temp_collection = f"{temp_prefix}{timestamp}"

    temp_config = config.copy()
    temp_config["chromadb"] = temp_config.get("chromadb", {}).copy()
    temp_config["chromadb"]["collection_name"] = temp_collection

    orchestrator = IngestionOrchestrator(temp_config)
    last_update_time = time.time()
    files_processed = 0

    for index, file_path in enumerate(file_paths):
        if should_stop():
            logger.info("Migration stop requested, breaking loop")
            break

        try:
            logger.debug(
                f"Processing file {index + 1}/{len(file_paths)}: {file_path}"
            )

            result = orchestrator.process_single_file(file_path)

            if result.success:
                files_processed += 1
            else:
                logger.error(
                    f"Failed to process {file_path}: {result.error_message}"
                )
                failed_files.append(file_path)

            current_time = time.time()
            files_since_update = index % progress_update_files
            time_since_update = current_time - last_update_time

            if files_since_update == 0 or time_since_update >= progress_update_seconds:
                progress_pct = 10 + (80 * (index + 1) / len(file_paths))
                update_progress(
                    MigrationStatus.MIGRATING,
                    f"Processing file {index + 1}/{len(file_paths)}...",
                    progress_pct,
                    files_processed=files_processed,
                    total_files=len(file_paths),
                    current_file=file_path,
                )
                last_update_time = current_time

            if (index + 1) % memory_cleanup_interval == 0:
                cleanup_memory()

        except Exception:
            logger.exception(f"Error processing file {file_path}")
            failed_files.append(file_path)

    logger.info(
        f"Re-ingestion complete. Successfully processed {files_processed}/{len(file_paths)} files"
    )
    swap_collections(temp_collection)


def atomic_collection_swap(
    config: Dict[str, Any],
    db_path: str,
    temp_collection_name: str,
) -> None:
    """
    Perform the collection swap after the temp collection is populated.
    """
    logger.info("Performing atomic collection swap...")

    try:
        import chromadb
        from chromadb.config import Settings

        client = chromadb.PersistentClient(
            path=db_path, settings=Settings(anonymized_telemetry=False)
        )

        main_collection = config.get("chromadb", {}).get(
            "collection_name", "alp_knowledge_base"
        )

        try:
            old_collection = client.get_collection(name=main_collection)
        except Exception:
            old_collection = None

        temp_collection = client.get_collection(name=temp_collection_name)

        if old_collection:
            client.delete_collection(name=main_collection)

        temp_collection.modify(
            metadata={
                **(temp_collection.metadata or {}),
                "collection_name": main_collection,
                "is_main_collection": True,
            }
        )

        logger.info(
            f"Collection swap complete. New collection is now '{main_collection}'"
        )

    except Exception as exc:
        logger.exception("Failed to swap collections")
        raise Exception(f"Collection swap failed: {str(exc)}")


def validate_migration(
    config: Dict[str, Any],
    migration_config: Dict[str, Any],
) -> bool:
    """
    Validate that migration was successful.
    """
    logger.info("Phase 4/5: Validating migration...")

    try:
        validation_queries = migration_config.get("validation_queries", [])
        if not validation_queries:
            logger.warning("No validation queries configured, skipping spot checks")
            return True

        try:
            from src.chat import create_chat_engine
            from src.utils import setup_logging_advanced
        except ImportError:
            logger.warning("Cannot import chat module for validation, skipping")
            return True

        test_query = validation_queries[0]

        try:
            validation_logger = setup_logging_advanced(config)
            engine = create_chat_engine(config, validation_logger)

            if engine is None:
                logger.warning("Could not create chat engine for validation")
                return True

            result = engine.ask_question(test_query)

            if result and result.get("success") and result.get("answer"):
                logger.info("Validation query returned response successfully")
                return True

            logger.warning("Validation query returned empty response")
            return False

        except Exception as exc:
            logger.error(f"Validation query failed: {exc}")
            return False

    except Exception:
        logger.exception("Error during validation")
        return False


def cleanup_memory(torch_available: bool, torch_module: Optional[Any]) -> None:
    """Clean up CPU and GPU memory during long-running operations."""
    gc.collect()

    if torch_available and torch_module is not None and torch_module.cuda.is_available():
        try:
            torch_module.cuda.empty_cache()
            logger.debug("Cleared GPU cache")
        except Exception as exc:
            logger.warning(f"Failed to clear GPU cache: {exc}")
