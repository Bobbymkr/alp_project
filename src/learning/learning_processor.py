"""
Learning Processor - Content Processing Pipeline

This module processes approved resources:
- Extract text from PDFs, videos, audio
- Chunk content semantically
- Generate embeddings
- Extract insights via LLM
- Store in vector database
- Delete raw content (zero-retention)

The processor integrates with existing ALP components:
- ChatEngine for insight extraction
- EmbeddingGenerator for embeddings
- ChromaDB for vector storage
- Whisper for transcription (when available)

Processing Pipeline:
    1. Download/fetch content
    2. Extract text (PDF, audio, video)
    3. Chunk into semantic units
    4. Generate embeddings
    5. Extract insights via LLM
    6. Store in ChromaDB
    7. Delete raw content
    8. Update goal progress

Usage:
    from src.learning.learning_processor import LearningProcessor

    processor = LearningProcessor(
        session=db_session,
        chat_engine=chat_engine,
        embedding_generator=embedder,
        chromadb_manager=vector_store,
    )

    result = await processor.process_resource(
        resource=resource,
        job=processing_job,
    )
"""

import logging
import os
import time
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.learning.models import (
    DiscoveredResource,
    ProcessingJob,
    JobStatus,
    LearnedResource,
    DeletionLog,
    SourceType,
)

logger = logging.getLogger(__name__)


class ProcessingError(Exception):
    """Raised when processing fails."""

    pass


class ContentChunk:
    """Represents a chunk of content with metadata."""

    def __init__(
        self,
        text: str,
        chunk_index: int,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.text = text
        self.chunk_index = chunk_index
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "chunk_index": self.chunk_index,
            "metadata": self.metadata,
        }


class ExtractionResult:
    """Result of content extraction."""

    def __init__(
        self,
        text: str,
        source_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.text = text
        self.source_path = source_path
        self.metadata = metadata or {}
        self.temp_files: List[str] = []

    def add_temp_file(self, path: str):
        """Track a temporary file for cleanup."""
        self.temp_files.append(path)


class InsightExtraction:
    """Result of insight extraction."""

    def __init__(
        self,
        key_insights: List[str],
        action_items: List[str],
        decision_frameworks: List[str],
        cross_references: List[str],
        confidence: float = 0.5,
    ):
        self.key_insights = key_insights
        self.action_items = action_items
        self.decision_frameworks = decision_frameworks
        self.cross_references = cross_references
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key_insights": self.key_insights,
            "action_items": self.action_items,
            "decision_frameworks": self.decision_frameworks,
            "cross_references": self.cross_references,
            "confidence": self.confidence,
        }


class LearningProcessor:
    """
    Processes approved resources into learned content.

    Responsibilities:
    - Content extraction (PDF, audio, video, text)
    - Semantic chunking
    - Embedding generation
    - Insight extraction via LLM
    - Vector storage in ChromaDB
    - Zero-retention cleanup
    """

    INSIGHT_PROMPT = """Analyze the following content and extract actionable learning insights.

CONTENT:
{content}

GOAL CONTEXT: {goal_context}

Extract insights in these categories and output as JSON:
{{
    "key_insights": ["insight1", "insight2", ...],  // 3-5 main takeaways
    "action_items": ["action1", "action2", ...],  // Specific actions to take
    "decision_frameworks": ["If X then Y", ...],  // Decision rules or heuristics
    "cross_references": ["Related to concept X", ...],  // Connections to other topics
    "confidence": 0.85  // Your confidence in these insights (0-1)
}}

Output the JSON only, no other text."""

    def __init__(
        self,
        session: AsyncSession,
        chat_engine: Optional[Any] = None,
        embedding_generator: Optional[Any] = None,
        chromadb_manager: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the learning processor.

        Args:
            session: Database session
            chat_engine: For insight extraction (ChatEngine)
            embedding_generator: For embeddings (EmbeddingGenerator)
            chromadb_manager: For vector storage (ChromaDBManager)
            config: Optional configuration
        """
        self.session = session
        self.chat_engine = chat_engine
        self.embedding_generator = embedding_generator
        self.chromadb_manager = chromadb_manager
        self.config = config or {}

        self.temp_dir = Path(self.config.get("temp_dir", "./data/temp_learning"))
        self.temp_dir.mkdir(parents=True, exist_ok=True)

        self.chunk_size = self.config.get("chunk_size", 500)
        self.chunk_overlap = self.config.get("chunk_overlap", 50)
        self.max_content_length = self.config.get("max_content_length", 10000)
        self.learning_collection = self.config.get(
            "learning_collection", "learned_content"
        )

    async def process_resource(
        self,
        resource: DiscoveredResource,
        job: ProcessingJob,
    ) -> Optional[LearnedResource]:
        """
        Process an approved resource.

        This is the main entry point for processing.

        Args:
            resource: The resource to process
            job: The processing job

        Returns:
            LearnedResource if successful, None otherwise
        """
        start_time = time.time()
        extraction_result = None

        try:
            # Update job status
            job.update_status(JobStatus.PROCESSING)
            await self.session.flush()

            # Step 1: Extract content
            job.update_status(JobStatus.EXTRACTING)
            await self.session.flush()

            extraction_result = await self._extract_content(resource)

            if not extraction_result or not extraction_result.text:
                raise ProcessingError("Failed to extract content")

            # Step 2: Chunk content
            job.update_status(JobStatus.CHUNKING)
            await self.session.flush()

            chunks = self._chunk_content(extraction_result.text)
            job.chunks_created = len(chunks)
            await self.session.flush()

            # Step 3: Generate embeddings
            job.update_status(JobStatus.EMBEDDING)
            await self.session.flush()

            await self._store_embeddings(resource, chunks, job)

            # Step 4: Extract insights
            job.update_status(JobStatus.EXTRACTING_INSIGHTS)
            await self.session.flush()

            insights = await self._extract_insights(
                extraction_result.text,
                goal_context=resource.title,
            )

            job.insights_extracted = len(insights.key_insights)
            await self.session.flush()

            # Step 5: Create learned resource
            learned = LearnedResource(
                original_resource_id=resource.id,
                goal_id=job.goal_id,
                source_type=resource.source_type,
                title=resource.title,
                author_or_channel=resource.author_or_channel,
                url=resource.url,
                key_insights=insights.key_insights,
                action_items=insights.action_items,
                decision_frameworks=insights.decision_frameworks,
                cross_references=insights.cross_references,
            )

            self.session.add(learned)

            # Step 6: Delete raw content (zero-retention)
            job.update_status(JobStatus.DELETING_RAW)
            await self.session.flush()

            deleted_paths = await self._delete_temp_content(extraction_result)

            # Log deletion
            if deleted_paths:
                deletion_log = DeletionLog(
                    resource_id=resource.id,
                    deleted_paths=deleted_paths,
                )
                self.session.add(deletion_log)

            learned.raw_content_deleted = True
            learned.deleted_at = datetime.now(timezone.utc)

            # Step 7: Complete
            processing_time = time.time() - start_time
            job.complete(processing_time)
            resource.status = "learned"

            await self.session.flush()

            logger.info(f"Processed resource {resource.id} in {processing_time:.2f}s")
            return learned

        except Exception as e:
            logger.error(f"Processing failed for {resource.id}: {e}")
            job.fail(str(e))
            resource.status = "failed"
            await self.session.flush()

            # Cleanup on failure
            if extraction_result:
                await self._delete_temp_content(extraction_result)

            return None

    async def _extract_content(
        self,
        resource: DiscoveredResource,
    ) -> Optional[ExtractionResult]:
        """
        Extract text content from a resource.

        Handles different source types appropriately.
        """
        source_type = resource.source_type

        if source_type in [SourceType.ARXIV_CATEGORY, SourceType.ARXIV_AUTHOR]:
            return await self._extract_from_url(resource.url, "pdf")

        elif source_type in [SourceType.YOUTUBE_CHANNEL, SourceType.YOUTUBE_PLAYLIST]:
            return await self._extract_from_url(resource.url, "video")

        elif source_type == SourceType.PODCAST_RSS:
            return await self._extract_from_url(resource.url, "audio")

        elif source_type in [SourceType.BLOG_RSS, SourceType.WEB_DOMAIN]:
            return await self._extract_from_url(resource.url, "web")

        elif source_type == SourceType.MANUAL_UPLOAD:
            return await self._extract_from_url(resource.url, "auto")

        else:
            logger.warning(f"Unknown source type: {source_type}")
            return None

    async def _extract_from_url(
        self,
        url: str,
        content_type: str,
    ) -> Optional[ExtractionResult]:
        """
        Extract content from a URL.

        For Phase 1, this is a placeholder that returns mock content.
        In production, this would:
        - Download PDFs and extract text
        - Download audio/video and transcribe with Whisper
        - Scrape web content

        Args:
            url: The URL to extract from
            content_type: Type hint (pdf, video, audio, web)

        Returns:
            ExtractionResult with extracted text
        """
        # Placeholder for Phase 1
        # In production, integrate with:
        # - src/ingestion/pdf_processor.py for PDFs
        # - src/ingestion/audio_loader.py for audio/video
        # - Whisper for transcription

        logger.info(f"Extracting content from {url} (type: {content_type})")

        # Mock extraction for testing
        return ExtractionResult(
            text=f"Placeholder content extracted from {url}. "
            f"This is mock content for testing the learning pipeline. "
            f"In production, this would be actual extracted text from the resource.",
            source_path=None,
            metadata={"url": url, "type": content_type},
        )

    def _chunk_content(
        self,
        text: str,
        chunk_size: Optional[int] = None,
        overlap: Optional[int] = None,
    ) -> List[ContentChunk]:
        """
        Chunk content into semantic units.

        Uses a simple sentence-aware chunking strategy.
        For better chunking, integrate with src/ingestion/text_chunker.py

        Args:
            text: The text to chunk
            chunk_size: Target chunk size (default from config)
            overlap: Overlap between chunks

        Returns:
            List of ContentChunk objects
        """
        chunk_size = chunk_size or self.chunk_size
        overlap = overlap or self.chunk_overlap

        # Split into sentences
        sentences = self._split_sentences(text)

        chunks = []
        current_chunk = []
        current_length = 0
        chunk_index = 0

        for sentence in sentences:
            sentence_length = len(sentence)

            if current_length + sentence_length > chunk_size and current_chunk:
                # Save current chunk
                chunk_text = " ".join(current_chunk)
                chunks.append(
                    ContentChunk(
                        text=chunk_text,
                        chunk_index=chunk_index,
                        metadata={"word_count": len(chunk_text.split())},
                    )
                )
                chunk_index += 1

                # Start new chunk with overlap
                overlap_sentences = (
                    current_chunk[-2:] if len(current_chunk) > 2 else current_chunk
                )
                current_chunk = overlap_sentences
                current_length = sum(len(s) for s in overlap_sentences)

            current_chunk.append(sentence)
            current_length += sentence_length

        # Add final chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append(
                ContentChunk(
                    text=chunk_text,
                    chunk_index=chunk_index,
                    metadata={"word_count": len(chunk_text.split())},
                )
            )

        logger.debug(f"Created {len(chunks)} chunks from {len(text)} characters")
        return chunks

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        # For better results, use nltk or spaCy
        sentence_endings = r"(?<=[.!?])\s+"
        sentences = re.split(sentence_endings, text)
        return [s.strip() for s in sentences if s.strip()]

    async def _store_embeddings(
        self,
        resource: DiscoveredResource,
        chunks: List[ContentChunk],
        job: ProcessingJob,
    ) -> bool:
        """
        Store chunk embeddings in ChromaDB.

        Args:
            resource: The resource being processed
            chunks: Content chunks
            job: Processing job

        Returns:
            True if successful
        """
        if not self.chromadb_manager or not self.embedding_generator:
            logger.warning("No ChromaDB or embedding generator available")
            return False

        try:
            # Generate embeddings for all chunks
            texts = [chunk.text for chunk in chunks]

            # Try to generate embeddings
            embeddings = await self._generate_embeddings(texts)

            if not embeddings:
                return False

            # Store in ChromaDB
            ids = [f"{resource.id}_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    **chunk.metadata,
                    "resource_id": resource.id,
                    "goal_id": job.goal_id,
                    "source_type": resource.source_type.value
                    if resource.source_type
                    else None,
                    "title": resource.title[:200],  # Truncate for metadata
                }
                for chunk in chunks
            ]

            # Use ChromaDB manager
            await self._add_to_collection(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )

            logger.info(f"Stored {len(chunks)} embeddings for resource {resource.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to store embeddings: {e}")
            return False

    async def _generate_embeddings(
        self, texts: List[str]
    ) -> Optional[List[List[float]]]:
        """Generate embeddings for texts."""
        if not self.embedding_generator:
            return None

        try:
            # Try common embedding generator interfaces
            if hasattr(self.embedding_generator, "generate_batch"):
                result = self.embedding_generator.generate_batch(texts)
                if hasattr(result, "__await__"):
                    return await result
                return result

            if hasattr(self.embedding_generator, "embed_documents"):
                return self.embedding_generator.embed_documents(texts)

            if hasattr(self.embedding_generator, "encode"):
                return self.embedding_generator.encode(texts)

            logger.warning("Could not find embedding method")
            return None

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return None

    async def _add_to_collection(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ):
        """Add documents to ChromaDB collection."""
        try:
            # Ensure collection exists
            collection_name = self.learning_collection

            # Try to get or create collection
            if hasattr(self.chromadb_manager, "get_or_create_collection"):
                collection = self.chromadb_manager.get_or_create_collection(
                    collection_name
                )
            elif hasattr(self.chromadb_manager, "get_collection"):
                collection = self.chromadb_manager.get_collection(collection_name)
            else:
                # Direct client access
                collection = self.chromadb_manager

            # Add documents
            if hasattr(collection, "add"):
                collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=documents,
                    metadatas=metadatas,
                )
            else:
                logger.warning("Could not add to collection")

        except Exception as e:
            logger.error(f"Failed to add to ChromaDB: {e}")
            raise

    async def _extract_insights(
        self,
        content: str,
        goal_context: str,
    ) -> InsightExtraction:
        """
        Extract insights from content using LLM.

        Args:
            content: The content to analyze
            goal_context: Context about the learning goal

        Returns:
            InsightExtraction with structured insights
        """
        if not self.chat_engine:
            logger.warning("No chat engine available, using fallback insights")
            return self._create_fallback_insights(content)

        # Truncate content if needed
        if len(content) > self.max_content_length:
            content = content[: self.max_content_length] + "..."

        prompt = self.INSIGHT_PROMPT.format(
            content=content,
            goal_context=goal_context,
        )

        try:
            response = await self._call_chat_engine(prompt)

            if response:
                data = self._parse_json_response(response)
                if data:
                    return InsightExtraction(
                        key_insights=data.get("key_insights", [])[:5],
                        action_items=data.get("action_items", [])[:5],
                        decision_frameworks=data.get("decision_frameworks", [])[:3],
                        cross_references=data.get("cross_references", [])[:3],
                        confidence=data.get("confidence", 0.5),
                    )
        except Exception as e:
            logger.error(f"Insight extraction failed: {e}")

        return self._create_fallback_insights(content)

    def _create_fallback_insights(self, content: str) -> InsightExtraction:
        """Create basic insights when LLM is unavailable."""
        sentences = self._split_sentences(content)

        # Use first few sentences as key insights
        key_insights = sentences[:3] if len(sentences) >= 3 else sentences

        return InsightExtraction(
            key_insights=key_insights,
            action_items=["Review the full content for actionable items"],
            decision_frameworks=[],
            cross_references=[],
            confidence=0.3,
        )

    async def _call_chat_engine(self, prompt: str) -> Optional[str]:
        """Call the chat engine with a prompt."""
        try:
            if hasattr(self.chat_engine, "generate_async"):
                return await self.chat_engine.generate_async(prompt)

            if hasattr(self.chat_engine, "generate_answer"):
                result = self.chat_engine.generate_answer(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            if callable(self.chat_engine):
                result = self.chat_engine(prompt)
                if hasattr(result, "__await__"):
                    return await result
                return result

            return None

        except Exception as e:
            logger.error(f"Chat engine call failed: {e}")
            return None

    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse JSON from LLM response."""
        if not response:
            return None

        response = response.strip()

        # Try direct parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Try to extract from markdown
        code_block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
        if code_block:
            try:
                return json.loads(code_block.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find JSON object
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return None

    async def _delete_temp_content(
        self,
        extraction_result: ExtractionResult,
    ) -> List[str]:
        """
        Delete temporary content files.

        Implements zero-retention policy.

        Args:
            extraction_result: Contains paths to delete

        Returns:
            List of deleted paths
        """
        deleted = []

        # Delete tracked temp files
        for path in extraction_result.temp_files:
            try:
                if os.path.exists(path):
                    os.remove(path)
                    deleted.append(path)
                    logger.debug(f"Deleted temp file: {path}")
            except Exception as e:
                logger.warning(f"Failed to delete {path}: {e}")

        # Delete source path if exists
        if extraction_result.source_path:
            try:
                if os.path.exists(extraction_result.source_path):
                    os.remove(extraction_result.source_path)
                    deleted.append(extraction_result.source_path)
            except Exception as e:
                logger.warning(f"Failed to delete source: {e}")

        return deleted

    async def search_learned_content(
        self,
        query: str,
        goal_id: Optional[str] = None,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search learned content in ChromaDB.

        Args:
            query: Search query
            goal_id: Optional goal filter
            n_results: Number of results

        Returns:
            List of matching documents with metadata
        """
        if not self.chromadb_manager or not self.embedding_generator:
            return []

        try:
            # Generate query embedding
            query_embeddings = await self._generate_embeddings([query])

            if not query_embeddings:
                return []

            # Query ChromaDB
            where_filter = None
            if goal_id:
                where_filter = {"goal_id": goal_id}

            # Get collection and query
            if hasattr(self.chromadb_manager, "get_collection"):
                collection = self.chromadb_manager.get_collection(
                    self.learning_collection
                )
            else:
                collection = self.chromadb_manager

            if hasattr(collection, "query"):
                results = collection.query(
                    query_embeddings=query_embeddings,
                    n_results=n_results,
                    where=where_filter,
                    include=["documents", "metadatas", "distances"],
                )

                # Format results
                formatted = []
                for i in range(len(results.get("ids", [[]])[0])):
                    formatted.append(
                        {
                            "id": results["ids"][0][i] if results.get("ids") else None,
                            "document": results["documents"][0][i]
                            if results.get("documents")
                            else None,
                            "metadata": results["metadatas"][0][i]
                            if results.get("metadatas")
                            else None,
                            "distance": results["distances"][0][i]
                            if results.get("distances")
                            else None,
                        }
                    )

                return formatted

            return []

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    async def get_processing_statistics(self) -> Dict[str, Any]:
        """Get processing statistics."""
        result = await self.session.execute(
            select(ProcessingJob.status, func.count(ProcessingJob.id)).group_by(
                ProcessingJob.status
            )
        )

        stats = {"by_status": {}, "total": 0}

        for row in result:
            status = row[0].value if row[0] else "unknown"
            count = row[1]
            stats["by_status"][status] = count
            stats["total"] += count

        return stats
