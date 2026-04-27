"""
Async Ingestion Pipeline Orchestrator for ALP

Provides asynchronous processing capabilities for faster document ingestion.

This module provides:
- AsyncIngestionPipeline: Asynchronous version of the ingestion pipeline
- Parallel processing of multiple files
- Async version of UniversalLoader
- Performance monitoring and optimization

Dependencies:
- asyncio for async processing
- concurrent.futures for thread/process pools
"""

import asyncio
import logging
import os
import time
import hashlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.ingestion.pdf_processor import PDFProcessor
from src.ingestion.text_chunker import TextChunker
from src.ingestion.embedding_generator import EmbeddingGenerator
from src.interfaces.factories import create_vector_store_from_config
from src.ingestion.pipeline import (
    UniversalLoader,
    CLARADeepCompressor,
    ProcessingResult,
    IngestionReport,
)


@dataclass
class AsyncProcessingResult(ProcessingResult):
    """Result of async processing a single file."""

    worker_id: int = 0


@dataclass
class AsyncIngestionReport(IngestionReport):
    """Report of async directory processing operation."""

    peak_workers: int = 0
    total_work_time: float = 0.0


class AsyncUniversalLoader:
    """
    Async version of UniversalLoader for parallel processing.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize async universal loader."""
        self.config = config
        self.logger = logger
        self._loader = UniversalLoader(config, logger)

    async def load(
        self, source: str, use_vision: bool = False, **kwargs
    ) -> Optional[str]:
        """Async version of load method using thread pool."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None, self._loader.load, source, use_vision, **kwargs
        )


class AsyncIngestionPipeline:
    """
    Asynchronous version of the ingestion pipeline for parallel processing.

    Pipeline steps:
    1. Validate file path
    2. Calculate file hash
    3. Check for duplicates
    4. Extract metadata
    5. Extract text (page-by-page)
    6. Chunk text
    7. Generate embeddings
    8. Store in ChromaDB
    9. Update processing history

    Supports:
    - Parallel file processing
    - Async/await interface
    - Configurable worker pool
    - Performance monitoring

    Example:
        >>> pipeline = AsyncIngestionPipeline(config, logger)
        >>> report = await pipeline.process_directory("docs/", max_workers=4)
        >>> print(f"Processed {report.success_count} files")
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """Initialize the async ingestion pipeline."""
        self.config = config
        self.logger = logger

        self.pdf_processor = PDFProcessor(config, logger)
        self.text_chunker = TextChunker(config, logger)
        self.embedding_generator = EmbeddingGenerator(config, logger)
        self.chromadb_manager = create_vector_store_from_config(config, logger)
        self.universal_loader = AsyncUniversalLoader(config, logger)
        self.clara_compressor = CLARADeepCompressor(config, logger)

        self.skip_existing = config.get("processing", {}).get("skip_existing", False)

        # Performance configuration
        perf_config = config.get("performance", {})
        self.max_workers = perf_config.get("max_workers", min(4, os.cpu_count() or 4))
        self.use_process_pool = perf_config.get("use_process_pool", False)
        self.logger.info(
            f"AsyncIngestionPipeline initialized with {self.max_workers} workers"
        )

        # Initialize the embedding model warmup
        self._model_warmed_up = False

    async def warmup(self) -> None:
        """Warm up the embedding model to avoid cold start."""
        if self._model_warmed_up:
            return

        try:
            self.logger.debug("Warming up embedding model")
            await asyncio.to_thread(
                self.embedding_generator.initialize_model, warmup=True
            )
            self._model_warmed_up = True
        except Exception as e:
            self.logger.warning(f"Model warmup failed: {e}")

    async def process_file(
        self, file_path: str, worker_id: int = 0
    ) -> AsyncProcessingResult:
        """Async version of process_file method."""
        start_time = time.time()

        try:
            if not await asyncio.to_thread(os.path.exists, file_path):
                error_msg = f"File not found: {file_path}"
                self.logger.error(error_msg)
                from src.utils import log_failed_file

                await asyncio.to_thread(
                    log_failed_file, file_path, error_msg, self.config
                )
                return AsyncProcessingResult(
                    success=False,
                    file_path=file_path,
                    chunks_created=0,
                    error_message=error_msg,
                    processing_time=time.time() - start_time,
                    worker_id=worker_id,
                )

            # Calculate file hash
            file_hash = await asyncio.to_thread(self._calculate_file_hash, file_path)

            # Check for duplicates
            if self.skip_existing:
                if self.chromadb_manager.collection is None:
                    await asyncio.to_thread(self.chromadb_manager.initialize_collection)

                is_duplicate = await asyncio.to_thread(
                    self.chromadb_manager.check_duplicate, file_hash
                )

                if is_duplicate:
                    self.logger.info(
                        f"File already processed (duplicate detected): {file_path}"
                    )
                    return AsyncProcessingResult(
                        success=True,
                        file_path=file_path,
                        chunks_created=0,
                        error_message=None,
                        processing_time=time.time() - start_time,
                        worker_id=worker_id,
                    )

            # Extract metadata
            metadata = await asyncio.to_thread(
                self.pdf_processor.extract_metadata, file_path
            )
            metadata["source_file"] = file_path
            metadata["file_hash"] = file_hash

            # Extract text
            page_data = await asyncio.to_thread(
                self.pdf_processor.extract_text, file_path
            )

            if page_data is None:
                error_msg = "Text extraction failed"
                self.logger.error(f"{error_msg}: {file_path}")
                from src.utils import log_failed_file

                await asyncio.to_thread(
                    log_failed_file, file_path, error_msg, self.config
                )
                return AsyncProcessingResult(
                    success=False,
                    file_path=file_path,
                    chunks_created=0,
                    error_message=error_msg,
                    processing_time=time.time() - start_time,
                    worker_id=worker_id,
                )

            if self.chromadb_manager.collection is None:
                await asyncio.to_thread(self.chromadb_manager.initialize_collection)

            total_chunks = 0

            # Process pages (can be parallelized further if needed)
            for text_content, page_number in page_data:
                try:
                    page_metadata = {**metadata, "page_number": page_number}

                    chunks = await asyncio.to_thread(
                        self.text_chunker.chunk_text, text_content, page_metadata
                    )

                    if not chunks:
                        continue

                    if await asyncio.to_thread(
                        self.text_chunker.validate_chunks, chunks
                    ):
                        embeddings = await asyncio.to_thread(
                            self.embedding_generator.generate_embeddings, chunks
                        )

                        if embeddings:
                            await asyncio.to_thread(
                                self.chromadb_manager.add_documents,
                                chunks,
                                embeddings,
                                file_hash,
                                page_metadata,
                            )
                            total_chunks += len(chunks)

                except Exception as page_error:
                    self.logger.warning(
                        f"Error processing page {page_number} of {file_path}: {page_error}"
                    )
                    continue

            self.logger.info(
                f"Successfully processed {file_path}: {total_chunks} chunks created"
            )

            return AsyncProcessingResult(
                success=True,
                file_path=file_path,
                chunks_created=total_chunks,
                error_message=None,
                processing_time=time.time() - start_time,
                worker_id=worker_id,
            )

        except Exception as e:
            error_msg = f"Error processing file: {str(e)}"
            self.logger.error(f"{error_msg}: {file_path}")
            from src.utils import log_failed_file

            await asyncio.to_thread(log_failed_file, file_path, error_msg, self.config)
            return AsyncProcessingResult(
                success=False,
                file_path=file_path,
                chunks_created=0,
                error_message=error_msg,
                processing_time=time.time() - start_time,
                worker_id=worker_id,
            )

    async def process_directory(
        self, directory: str, file_types: List[str] = None
    ) -> AsyncIngestionReport:
        """Async version of process_directory with parallel processing."""
        if file_types is None:
            file_types = [".pdf"]

        start_time = time.time()
        success_count = 0
        failure_count = 0
        total_chunks = 0
        total_work_time = 0.0

        # Find files to process
        files = await asyncio.to_thread(self._find_files, directory, file_types)
        self.logger.info(f"Found {len(files)} files to process in {directory}")

        if not files:
            return AsyncIngestionReport(
                success_count=0,
                failure_count=0,
                total_files=0,
                total_chunks=0,
                processing_time=0.0,
                peak_workers=0,
                total_work_time=0.0,
            )

        # Warm up model before processing
        await self.warmup()

        # Create executor based on config
        executor_cls = (
            ProcessPoolExecutor if self.use_process_pool else ThreadPoolExecutor
        )
        results = []

        # Process files in parallel
        with executor_cls(max_workers=self.max_workers) as executor:
            loop = asyncio.get_running_loop()
            tasks = []

            for i, file_path in enumerate(files):
                worker_id = i % self.max_workers
                task = loop.run_in_executor(
                    executor, self._run_sync_process_file, file_path, worker_id
                )
                tasks.append(task)

            self.logger.debug(
                f"Processing {len(tasks)} files with {self.max_workers} workers"
            )

            # Collect results
            for task in as_completed(tasks):
                result = await task
                results.append(result)

                if result.success:
                    success_count += 1
                    total_chunks += result.chunks_created
                    await self._update_history(result)
                else:
                    failure_count += 1

                total_work_time += result.processing_time

        # Generate report
        report = AsyncIngestionReport(
            success_count=success_count,
            failure_count=failure_count,
            total_files=success_count + failure_count,
            total_chunks=total_chunks,
            processing_time=time.time() - start_time,
            peak_workers=self.max_workers,
            total_work_time=total_work_time,
        )

        self.logger.info(
            f"Generated report: {success_count} successful, "
            f"{failure_count} failed, {total_chunks} chunks"
        )

        return report

    def _run_sync_process_file(
        self, file_path: str, worker_id: int
    ) -> AsyncProcessingResult:
        """Wrapper to run async process_file in sync context for executor."""
        return asyncio.run(self.process_file(file_path, worker_id))

    async def _update_history(self, result: AsyncProcessingResult):
        """Update processing history."""
        from src.utils import add_processing_record

        await asyncio.to_thread(
            add_processing_record,
            file_path=result.file_path,
            file_hash="",
            chunks_created=result.chunks_created,
            status="success" if result.success else "failed",
            error_message=result.error_message,
            processing_time=result.processing_time,
        )

    def _find_files(self, directory: str, file_types: List[str]) -> List[str]:
        """Find files matching file types in directory (sync helper)."""
        files = []
        for f in os.listdir(directory):
            file_path = os.path.join(directory, f)
            if os.path.isfile(file_path):
                ext = os.path.splitext(f)[1].lower()
                if ext in file_types:
                    files.append(file_path)
        return files

    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file (sync helper)."""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()


def create_async_pipeline(
    config: Dict[str, Any], logger: logging.Logger
) -> AsyncIngestionPipeline:
    """Factory function to create AsyncIngestionPipeline instance."""
    return AsyncIngestionPipeline(config, logger)
