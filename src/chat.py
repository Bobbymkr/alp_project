"""
Chat Module for ALP - The Thinker (RAG Pipeline)
Version: 1.1 (Week 11 - Multi-Perspective Integration)
Description: Retrieval-Augmented Generation system for answering questions
Follows PROJECT RULES: Fail-Soft Policy, Log Everything, Simple Code
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional

# ChromaDB for vector retrieval
try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available. Chat functionality will not work.")

# Transformers for LLM
try:
    import asyncio

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available. Chat functionality will not work.")

# Import utilities
from src.utils import filter_retrieved_chunks, get_device_and_model, load_config

# Import CLARA fallback manager
try:
    from src.clara_fallback import CLARAFallbackManager

    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False
    logging.warning("CLARA fallback manager not available in chat module")

# Import Hierarchical Retriever for PageIndex
try:
    from src.retriever.hierarchical_retriever import (
        HierarchicalPageRetriever,
        create_hierarchical_retriever,
    )

    HIERARCHICAL_AVAILABLE = True
except ImportError:
    HIERARCHICAL_AVAILABLE = False
    logging.warning("Hierarchical retriever not available in chat module")

try:
    from src.perspective import (
        ConflictDetector,
        ConfidenceCalculator,
        DomainRegistry,
        MultiPerspectiveResponse,
        PerspectiveExtractor,
        PerspectiveType,
    )
    from src.perspective.models import ConflictCluster

    PERSPECTIVE_AVAILABLE = True
except ImportError:
    PERSPECTIVE_AVAILABLE = False
    logging.warning("Perspective module not available in chat module")


class ChatEngine:
    """
    RAG-based chat engine for ALP.

    This is "The Thinker" - it combines:
    - The Memory (ChromaDB retrieval)
    - The Brain (LLM generation)

    Implements strict prompting to prevent hallucinations.

    Architecture:
    1. User asks a question
    2. Retrieve top K relevant chunks from ChromaDB
    3. Format context from chunks
    4. Build strict prompt with context + question
    5. Generate answer using LLM
    6. Return answer with citations
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Set up the chat engine with configuration and logging.

        This prepares the chat engine but doesn't load the AI model yet.
        The actual model loading happens later (lazy initialization) to save memory.

        Args:
            config: Configuration dictionary (from config.yaml)
            logger: Logger instance for recording events

        Example:
            >>> engine = ChatEngine(config, logger)
            >>> # Engine is created but not yet initialized
        """
        self.config = config
        self.logger = logger
        self.chroma_client = None
        self.collection = None
        self.llm_pipeline = None
        self.tokenizer = None
        self.device = None
        self.model_name = None

        # Load RAG settings from config
        rag_config = config.get("rag", {})
        self.retrieval_top_k = rag_config.get("retrieval_top_k", 5)
        self.similarity_threshold = rag_config.get("similarity_threshold", 0.7)
        self.strict_mode = rag_config.get("strict_mode", True)
        self.include_citations = rag_config.get("include_citations", True)

        # Load model settings
        model_config = config.get("model", {})
        self.temperature = model_config.get("llm_temperature", 0.1)
        self.max_tokens = model_config.get("llm_max_tokens", 512)

        # ChromaDB settings
        chroma_config = config.get("chromadb", {})
        self.collection_name = chroma_config.get(
            "collection_name", "alp_knowledge_base"
        )
        self.persist_directory = chroma_config.get(
            "persist_directory", "data/chroma_db"
        )

        # CLARA settings for deep retrieval
        clara_config = config.get("clara", {})
        self.clara_enabled = clara_config.get("enabled", False)
        self.deep_collection_name = clara_config.get(
            "deep_collection_name", "alp_deep_knowledge_base"
        )
        self.compression_threshold = clara_config.get("compression_threshold", 4096)
        self.auto_switch_threshold = clara_config.get("auto_switch_threshold", 8192)
        self.use_hybrid_mode = clara_config.get("use_hybrid_mode", True)

        # Deep collection reference
        self.deep_collection = None

        # Initialize fallback manager
        if FALLBACK_AVAILABLE and self.clara_enabled:
            self.fallback_manager = CLARAFallbackManager(config, logger)
            self.logger.info("CLARA fallback manager initialized in chat engine")
        else:
            self.fallback_manager = None

        # PageIndex (Hierarchical Retrieval) settings
        pageindex_config = config.get("pageindex", {})
        self.pageindex_enabled = pageindex_config.get("enabled", False)
        self.hierarchical_retriever = None

        if self.pageindex_enabled and HIERARCHICAL_AVAILABLE:
            self.logger.info("PageIndex (hierarchical retrieval) enabled")
        elif self.pageindex_enabled:
            self.logger.warning(
                "PageIndex enabled but hierarchical retriever not available"
            )

        self.perspectives_enabled = (
            config.get("features", {}).get("perspectives_enabled", False)
            and PERSPECTIVE_AVAILABLE
        )

        self.perspective_extractor: Optional[Any] = None
        self.conflict_detector: Optional[Any] = None
        self.confidence_calculator: Optional[Any] = None
        self.domain_registry: Optional[Any] = None

        if self.perspectives_enabled:
            self.logger.info("Multi-Perspective mode enabled")
            self._init_perspective_components()

        self.logger.info("ChatEngine initialized")

    def filter_retrieved_chunks(self, question: str, retrieved_chunks: list) -> list:
        """
        Filters retrieved chunks to find "True Sources."
        Only keeps chunks that actually answer the question.

        This prevents fake citations by ensuring chunks are actually relevant
        to the specific question asked, not just similar-looking.

        Args:
            question: User's question (e.g., "What is a qubit?")
            retrieved_chunks: List of chunks from retrieve_context() with structure:
                          [{"content": str, "metadata": dict, "similarity": float}]

        Returns:
            List of chunks that pass relevance check. May be empty.
        """
        # Use the utility function we created
        return filter_retrieved_chunks(question, retrieved_chunks)

    def initialize(self) -> bool:
        """
        Load the AI model and connect to the knowledge database.

        This is called "lazy initialization" - we only load the heavy AI model
        when it's actually needed, not when the program starts. This saves memory
        and startup time.

        Steps performed:
        1. Connect to ChromaDB (the knowledge database)
        2. Load the AI language model (TinyLlama or Llama3)
        3. Verify everything is ready

        Returns:
            True if everything loaded successfully, False if something failed

        Example:
            >>> engine = ChatEngine(config, logger)
            >>> if engine.initialize():
            ...     print("Ready to answer questions!")
        """
        try:
            # Step 1: Initialize ChromaDB
            if not self._initialize_chromadb():
                return False

            # Step 2: Initialize LLM
            if not self._initialize_llm():
                return False

            self.logger.info("ChatEngine fully initialized")
            return True

        except Exception as e:
            error_msg = f"Error initializing ChatEngine: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def _initialize_chromadb(self) -> bool:
        """
        Connect to the knowledge database (ChromaDB).

        ChromaDB is where we store all the learned information from your books.
        Think of it like a library index that helps us find relevant information quickly.

        This function:
        1. Checks if the database exists
        2. Opens a connection to it
        3. Verifies we can access the stored knowledge

        Returns:
            True if connection successful, False if database not found or error

        Note:
            If this fails, you probably need to run "Ingest Books" first.
        """
        if not CHROMADB_AVAILABLE:
            error_msg = "ChromaDB not available. Install with: pip install chromadb"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

        try:
            # Check if database exists
            if not os.path.exists(self.persist_directory):
                error_msg = f"ChromaDB not found at {self.persist_directory}. Please ingest documents first."
                self.logger.error(error_msg)
                print(f"[FAIL] {error_msg}")
                return False

            # Initialize client
            self.chroma_client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )

            # Get collection
            self.collection = self.chroma_client.get_collection(
                name=self.collection_name
            )

            # Get collection stats
            doc_count = self.collection.count()

            # Initialize deep collection if CLARA is enabled
            if self.clara_enabled:
                self._initialize_deep_collection()

            # Initialize hierarchical retriever if PageIndex is enabled
            if self.pageindex_enabled and HIERARCHICAL_AVAILABLE and self.collection:
                try:
                    self.hierarchical_retriever = create_hierarchical_retriever(
                        vectorstore=self.collection,
                        config=self.config,
                        logger=self.logger,
                    )
                    self.logger.info("Hierarchical retriever initialized for PageIndex")
                except Exception as e:
                    self.logger.warning(
                        f"Failed to initialize hierarchical retriever: {e}"
                    )
                    self.hierarchical_retriever = None

            self.logger.info(f"ChromaDB connected: {doc_count} documents in collection")
            print(f"[PASS] ChromaDB connected: {doc_count} documents available")

            return True

        except Exception as e:
            error_msg = f"Error connecting to ChromaDB: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def _initialize_llm(self) -> bool:
        """
        Load the AI language model (the "brain" of the system).

        Automatically selects the right model for your hardware:
        - If you have an NVIDIA GPU: Uses Llama 3 (fast, powerful)
        - If you have a regular laptop: Uses TinyLlama (slower, but works)

        This is the step that takes 2-5 minutes on first run because it needs
        to download the AI model from the internet (several gigabytes).

        Returns:
            True if model loaded successfully, False if loading failed

        Note:
            On laptops (CPU mode), answers will take 30-60 seconds. This is normal!
        """
        if not TRANSFORMERS_AVAILABLE:
            error_msg = "Transformers not available. Install with: pip install transformers torch"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

        try:
            # Get device and model
            self.device, self.model_name = get_device_and_model()

            print(f"\n[INFO] Loading LLM model: {self.model_name}")
            print("   This may take a few minutes on first run...")

            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name, trust_remote_code=True
            )

            # Set pad token if not set
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            print("[PASS] Tokenizer loaded")

            # Load model with progress feedback
            print(f"   Downloading/loading model {self.model_name}...")
            print("   This may take several minutes on first run...")

            try:
                model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float16
                    if self.device == "cuda"
                    else torch.float32,
                    device_map=self.device if self.device == "cuda" else None,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                    resume_download=True,
                )
            except Exception:
                # Try again with different settings if first attempt fails
                print("   Retrying with different settings...")
                model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float32,  # Use float32 for better compatibility
                    trust_remote_code=True,
                    low_cpu_mem_usage=False,  # Disable this if causing issues
                )

            # Move to device if CPU
            if self.device == "cpu":
                model = model.to(self.device)

            print(f"[PASS] Model loaded on {self.device}")

            # Create pipeline
            self.llm_pipeline = pipeline(
                "text-generation",
                model=model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                max_new_tokens=self.max_tokens,
                temperature=self.temperature,
                do_sample=True if self.temperature > 0 else False,
                top_p=0.95,
                repetition_penalty=1.15,
            )

            self.logger.info(f"LLM initialized: {self.model_name} on {self.device}")
            print("[PASS] LLM ready for questions\n")

            return True

        except Exception as e:
            error_msg = f"Error loading LLM: {e}"
            self.logger.error(error_msg)
            print(f"[FAIL] {error_msg}")
            return False

    def retrieve_context(self, question: str) -> List[Dict[str, Any]]:
        """
        Search the knowledge database for information related to the question.

        This is like searching a library index. We convert your question into
        a mathematical representation (vector) and find the most similar pieces
        of text from your books.

        The search returns the top 5 most relevant chunks of text (configurable).

        Args:
            question: The user's question (e.g., "What is photosynthesis?")

        Returns:
            List of relevant text chunks, each containing:
            - content: The actual text from the book
            - metadata: Information about source (file, page number)
            - similarity: How relevant this chunk is (0.0 to 1.0)

        Example:
            >>> chunks = engine.retrieve_context("What is machine learning?")
            >>> print(f"Found {len(chunks)} relevant chunks")
            Found 5 relevant chunks
        """
        if self.collection is None:
            self.logger.error("ChromaDB collection not initialized")
            return []

        try:
            # Query ChromaDB for similar chunks
            results = self.collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k,
                include=["documents", "metadatas", "distances"],
            )

            # Format results
            chunks = []
            if results and results["documents"] and len(results["documents"]) > 0:
                documents = results["documents"][0]
                metadatas = results["metadatas"][0] if results["metadatas"] else []
                distances = results["distances"][0] if results["distances"] else []

                for idx, doc in enumerate(documents):
                    metadata = metadatas[idx] if idx < len(metadatas) else {}
                    distance = distances[idx] if idx < len(distances) else 1.0

                    # Convert distance to similarity (cosine distance -> similarity)
                    similarity = 1.0 - distance

                    chunks.append(
                        {"content": doc, "metadata": metadata, "similarity": similarity}
                    )

            self.logger.info(f"Retrieved {len(chunks)} chunks for question")
            return chunks

        except Exception as e:
            error_msg = f"Error retrieving context: {e}"
            self.logger.error(error_msg)
            return []

    def retrieve_hierarchical(self, question: str) -> List[Dict[str, Any]]:
        """
        Retrieve context using hierarchical PageIndex retrieval.

        Uses two-step retrieval for better precision:
        1. Find most relevant parent documents (pages/segments)
        2. Search for specific chunks within those parents

        This reduces noise by focusing on high-signal document areas.

        Args:
            question: The user's question

        Returns:
            List of relevant chunks with metadata
        """
        if self.hierarchical_retriever is None:
            self.logger.warning(
                "Hierarchical retriever not initialized, using standard retrieval"
            )
            return self.retrieve_context(question)

        try:
            # Use hierarchical retriever
            documents = self.hierarchical_retriever.invoke(question)

            # Convert Document objects to dict format expected by rest of pipeline
            chunks = []
            for doc in documents:
                # Extract metadata
                metadata = doc.metadata if hasattr(doc, "metadata") else {}

                # Get similarity score if available (default to 0.5 if not)
                similarity = metadata.get("similarity", 0.5)

                chunks.append(
                    {
                        "content": doc.page_content
                        if hasattr(doc, "page_content")
                        else str(doc),
                        "metadata": metadata,
                        "similarity": similarity,
                    }
                )

            self.logger.info(
                f"Hierarchical retrieval: {len(chunks)} chunks from {len(documents)} parent docs"
            )

            # If no chunks found, fall back to standard retrieval
            if not chunks and self.hierarchical_retriever.fallback_enabled:
                self.logger.info(
                    "No hierarchical results, falling back to standard retrieval"
                )
                return self.retrieve_context(question)

            return chunks

        except Exception as e:
            error_msg = f"Error in hierarchical retrieval: {e}"
            self.logger.error(error_msg)
            # Fail-soft: fall back to standard retrieval
            return self.retrieve_context(question)

    def retrieve_deep(
        self, question: str, use_deep: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Smart retriever that can search both standard and deep collections.

        This implements the "Reasoner" extension - intelligently choosing between
        standard RAG (fast) and CLARA mode (deep) based on query complexity
        and content requirements.

        Args:
            question: User's question or query
            use_deep: Force deep mode, otherwise auto-detect based on context

        Returns:
            List of relevant chunks with metadata from appropriate collection

        Usage:
            # Simple questions - use standard RAG (fast)
            chunks = engine.retrieve_deep("What is the company name?", use_deep=False)

            # Complex questions - use CLARA mode (deep)
            chunks = engine.retrieve_deep("Compare strategies across 5 documents", use_deep=True)
        """
        start_time = time.time()
        try:
            # Auto-detect if deep mode should be used
            if not use_deep and self.clara_enabled:
                use_deep = self._should_use_deep_mode(question)

            # Check fallback manager recommendations
            if self.fallback_manager:
                context_size = len(question) * 4  # Rough token estimation
                query_complexity = "complex" if use_deep else "simple"
                use_deep = self.fallback_manager.should_use_clara(
                    context_size, query_complexity
                )

            if use_deep and self.clara_enabled:
                result = self._retrieve_from_deep_collection(question)
            else:
                # Use standard retrieval
                result = self.retrieve_context(question)

            # Monitor performance
            if self.fallback_manager:
                retrieval_time = time.time() - start_time
                self.fallback_manager.monitor_performance(
                    "retrieval", retrieval_time, len(result) > 0
                )

            return result

        except Exception as e:
            retrieval_time = time.time() - start_time

            # Monitor performance failure
            if self.fallback_manager:
                self.fallback_manager.monitor_performance(
                    "retrieval", retrieval_time, False
                )

            self.logger.error(f"Error in retrieve_deep: {e}")
            # Fallback to standard retrieval
            return self.retrieve_context(question)

    def _should_use_deep_mode(self, question: str) -> bool:
        """
        Determine if deep mode should be used based on query analysis.

        Args:
            question: User question to analyze

        Returns:
            True if deep mode recommended, False for standard mode
        """
        # Simple queries use standard mode
        simple_indicators = [
            "what is",
            "name of",
            "who is",
            "where is",
            "when did",
            "how many",
            "list",
            "show",
            "find",
        ]

        # Complex queries use deep mode
        complex_indicators = [
            "compare",
            "analyze",
            "relationship between",
            "impact of",
            "difference",
            "summary",
            "across",
            "multiple",
            "various",
            "comprehensive",
            "detailed",
            "explain",
            "relationship",
        ]

        question_lower = question.lower().strip()

        # Check for complex indicators first
        for indicator in complex_indicators:
            if indicator in question_lower:
                self.logger.info(f"Deep mode triggered by keyword: '{indicator}'")
                return True

        # Check for simple indicators (avoid deep mode)
        for indicator in simple_indicators:
            if indicator in question_lower:
                self.logger.info(f"Standard mode selected by keyword: '{indicator}'")
                return False

        # Length-based decision
        if len(question) > 100:  # Long questions likely complex
            self.logger.info(
                f"Deep mode selected by question length: {len(question)} chars"
            )
            return True

        # Default to standard mode for short, simple questions
        return False

    def _retrieve_from_deep_collection(self, question: str) -> List[Dict[str, Any]]:
        """
        Retrieve from CLARA deep collection using memory tokens.

        Args:
            question: Query string

        Returns:
            List of relevant memory tokens with metadata
        """
        if self.deep_collection is None:
            # Initialize deep collection if not already done
            if not self._initialize_deep_collection():
                self.logger.error(
                    "Failed to initialize deep collection, falling back to standard"
                )
                return self.retrieve_context(question)

        try:
            # Query deep collection for relevant memory tokens
            results = self.deep_collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k,
                include=["documents", "metadatas", "distances"],
            )

            # Format results similar to standard retrieval
            chunks = []
            if results and results["documents"] and len(results["documents"]) > 0:
                documents = results["documents"][0]
                metadatas = results["metadatas"][0] if results["metadatas"] else []
                distances = results["distances"][0] if results["distances"] else []

                for idx, doc in enumerate(documents):
                    metadata = metadatas[idx] if idx < len(metadatas) else {}
                    distance = distances[idx] if idx < len(distances) else 1.0

                    # Convert distance to similarity
                    similarity = 1.0 - distance

                    # Enhance metadata with deep-specific info
                    enhanced_metadata = metadata.copy()
                    enhanced_metadata["collection_type"] = "deep"
                    enhanced_metadata["retrieval_mode"] = "clara"

                    chunks.append(
                        {
                            "content": doc,
                            "metadata": enhanced_metadata,
                            "similarity": similarity,
                        }
                    )

            self.logger.info(
                f"Retrieved {len(chunks)} memory tokens from deep collection"
            )
            return chunks

        except Exception as e:
            self.logger.error(f"Error retrieving from deep collection: {e}")
            # Fallback to standard retrieval
            return self.retrieve_context(question)

    def _initialize_deep_collection(self) -> bool:
        """
        Initialize connection to deep collection.

        Returns:
            True if successful, False otherwise
        """
        if not CHROMADB_AVAILABLE:
            self.logger.error("ChromaDB not available for deep collection")
            return False

        try:
            # Use same client as standard collection
            if self.chroma_client is None:
                return False

            # Get deep collection
            self.deep_collection = self.chroma_client.get_collection(
                name=self.deep_collection_name
            )

            # Get collection stats
            doc_count = self.deep_collection.count()
            self.logger.info(
                f"Deep collection connected: {doc_count} memory tokens available"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to initialize deep collection: {e}")
            return False

    def format_context(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Combine multiple text chunks into one formatted context string.

        Takes the chunks found by retrieve_context() and formats them nicely
        with source citations (which book and page each chunk came from).

        This formatted context is what gets sent to the AI model along with
        your question.

        Args:
            chunks: List of text chunks from retrieve_context()

        Returns:
            Formatted string with all chunks and their sources

        Example:
            >>> context = engine.format_context(chunks)
            >>> print(context)
            [Source 1: biology_book.pdf, Page 42]
            Photosynthesis is the process...

            [Source 2: science_textbook.pdf, Page 156]
            Plants use sunlight to...
        """
        if not chunks:
            return "No relevant information found in the knowledge base."

        context_parts = []
        for idx, chunk in enumerate(chunks, 1):
            content = chunk["content"]
            metadata = chunk["metadata"]

            # Extract source information
            source_file = metadata.get("source_file", "Unknown")
            page_number = metadata.get("page_number", "Unknown")

            # Format chunk with citation
            context_parts.append(
                f"[Source {idx}: {os.path.basename(source_file)}, Page {page_number}]\n{content}"
            )

        return "\n\n".join(context_parts)

    def build_prompt(self, question: str, context: str) -> str:
        """
        Create instructions for the AI model on how to answer the question.

        This is critical for preventing "hallucinations" (making up information).
        We give the AI very strict rules:
        1. Only use information from the provided context
        2. If the answer isn't in the context, say "I don't know"
        3. Don't use any external knowledge
        4. Be factual and concise

        Think of this as writing instructions for a very literal assistant who
        will follow them exactly.

        Args:
            question: The user's question
            context: The relevant text chunks from the books

        Returns:
            Complete prompt string with rules, context, and question

        Example:
            >>> prompt = engine.build_prompt("What is AI?", context)
            >>> # Prompt contains: rules + context + question
        """
        # Strict prompt template (Week 6 specification)
        prompt = f"""You are a helpful AI assistant that answers questions based ONLY on the provided context.

STRICT RULES:
1. Answer ONLY using information from the context below
2. If the answer is not in the context, respond with: "I don't know based on the provided context."
3. Do not use any external knowledge or make assumptions
4. Be concise and factual
5. Include source references when possible

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

        return prompt

    def generate_answer(self, prompt: str) -> str:
        """Synchronous wrapper for async generation."""
        return asyncio.run(self.generate_answer_async(prompt))

    async def generate_answer_async(self, prompt: str) -> str:
        """
        Asynchronous answer generation using the AI model.

        Args:
            prompt: Complete prompt with rules, context, and question

        Returns:
            Generated answer text (without prompt)

        Example:
            >>> answer = await engine.generate_answer_async(prompt)
            >>> print(answer)
        """
        if self.llm_pipeline is None:
            error_msg = "LLM not initialized"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

        try:
            # Show thinking message for CPU (slow processing)
            if self.device == "cpu":
                print(
                    "[INFO] Generating answer (this may take 30-60 seconds on CPU)..."
                )

            # Generate response asynchronously
            start_time = time.time()

            response = self.llm_pipeline(
                prompt,
                max_new_tokens=self.max_tokens,
                temperature=self.temperature,
                do_sample=True if self.temperature > 0 else False,
                pad_token_id=self.tokenizer.eos_token_id,
            )

            generation_time = time.time() - start_time

            # Extract generated text
            generated_text = response[0]["generated_text"]

            # Remove the prompt from the response
            answer = generated_text[len(prompt) :].strip()

            self.logger.info(f"Answer generated in {generation_time:.2f}s")

            if self.device == "cpu":
                print(f"[PASS] Answer generated in {generation_time:.2f}s\n")

            return answer

        except Exception as e:
            error_msg = f"Error generating answer: {e}"
            self.logger.error(error_msg)
            return f"Error: {error_msg}"

    def ask_question(self, question: str) -> Dict[str, Any]:
        """
        Answer a question using the RAG (Retrieval-Augmented Generation) pipeline.

        This is the main function you call to get an answer. It orchestrates
        the entire process:

        Step 1: Search the knowledge database for relevant information
        Step 2: Format the found information with citations
        Step 3: Create instructions for the AI model
        Step 4: Generate an answer using the AI model
        Step 5: Package the answer with source citations

        RAG means: First retrieve relevant information, then generate an answer
        based only on that information. This prevents the AI from making things up.

        Args:
            question: Your question (e.g., "What is machine learning?")

        Returns:
            Dictionary containing:
            - answer: The AI's answer to your question
            - sources: List of books and pages used (for verification)
            - chunks_used: How many text chunks were found
            - success: True if everything worked, False if error

        Example:
            >>> result = engine.ask_question("What is photosynthesis?")
            >>> print(result['answer'])
            Photosynthesis is the process by which plants...
            >>> print(result['sources'])
            [{'file': 'biology.pdf', 'page': 42, 'similarity': 0.95}]
        """
        try:
            # Step 1: Retrieve context (use hierarchical if enabled, otherwise standard)
            if self.pageindex_enabled and self.hierarchical_retriever:
                retrieved_chunks = self.retrieve_hierarchical(question)
                self.logger.debug("Using hierarchical retrieval (PageIndex)")
            else:
                retrieved_chunks = self.retrieve_deep(
                    question, use_deep=False
                )  # Auto-detect

            if not retrieved_chunks:
                return {
                    "answer": "I don't know based on the provided context. No relevant information was found in the knowledge base.",
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                }

            # Step 2: Filter to Truth (FAKE CITATION FILTER)
            relevant_chunks = filter_retrieved_chunks(question, retrieved_chunks)

            if not relevant_chunks:
                return {
                    "answer": "I don't know based on the provided context. No relevant information was found in the knowledge base.",
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                }

            # Step 3: Format context with ONLY relevant sources
            context = self.format_context(relevant_chunks)

            # Step 3: Build prompt
            prompt = self.build_prompt(question, context)

            # Step 4: Generate answer
            answer = self.generate_answer(prompt)

            # Step 5: Extract sources for citations (ONLY from relevant chunks)
            sources = []
            for chunk in relevant_chunks:
                metadata = chunk["metadata"]
                source_file = metadata.get("source_file", "Unknown")
                page_number = metadata.get("page_number", "Unknown")

                source_info = {
                    "file": os.path.basename(source_file),
                    "page": page_number,
                    "similarity": chunk["similarity"],
                }

                if source_info not in sources:
                    sources.append(source_info)

            return {
                "answer": answer,
                "sources": sources,
                "chunks_used": len(relevant_chunks),
                "success": True,
            }

        except Exception as e:
            error_msg = f"Error in ask_question: {e}"
            self.logger.error(error_msg)
            return {
                "answer": f"Error: {error_msg}",
                "sources": [],
                "chunks_used": 0,
                "success": False,
            }

    def format_response(self, result: Dict[str, Any]) -> str:
        """
        Format the answer and sources into a nice display format.

        Takes the raw result from ask_question() and formats it for display
        to the user, including:
        - The answer text
        - Source citations (which books and pages)
        - Relevance scores
        - Number of chunks used

        Args:
            result: Result dictionary from ask_question()

        Returns:
            Formatted string ready to print to the user

        Example:
            >>> result = engine.ask_question("What is AI?")
            >>> formatted = engine.format_response(result)
            >>> print(formatted)
            ANSWER:
            ------------------------------------------------------------
            Artificial Intelligence is...

            SOURCES:
            ------------------------------------------------------------
            1. ai_textbook.pdf (Page 15) - Relevance: 95.2%
            2. intro_to_ai.pdf (Page 3) - Relevance: 87.8%

            Chunks used: 5
        """
        output = []

        output.append("ANSWER:")
        output.append("-" * 60)
        output.append(result["answer"])
        output.append("")

        if self.include_citations and result["sources"]:
            output.append("SOURCES:")
            output.append("-" * 60)
            for idx, source in enumerate(result["sources"], 1):
                similarity_pct = source["similarity"] * 100
                output.append(
                    f"{idx}. {source['file']} (Page {source['page']}) - Relevance: {similarity_pct:.1f}%"
                )
            output.append("")

        output.append(f"Chunks used: {result['chunks_used']}")

        return "\n".join(output)

    def _init_perspective_components(self) -> None:
        """Initialize perspective-related components."""
        try:
            self.confidence_calculator = ConfidenceCalculator(self.config, self.logger)
            self.logger.info("Confidence calculator initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize confidence calculator: {e}")

        try:
            self.domain_registry = DomainRegistry(self.config, self.logger)
            self.logger.info("Domain registry initialized")
        except Exception as e:
            self.logger.warning(f"Failed to initialize domain registry: {e}")

    def _init_perspective_extractor(self) -> Optional[Any]:
        """Initialize perspective extractor lazily."""
        if self.perspective_extractor is not None:
            return self.perspective_extractor

        if not PERSPECTIVE_AVAILABLE or self.llm_pipeline is None:
            return None

        try:
            self.perspective_extractor = PerspectiveExtractor(
                self, self.config, self.logger
            )
            self.logger.info("Perspective extractor initialized")
            return self.perspective_extractor
        except Exception as e:
            self.logger.error(f"Failed to initialize perspective extractor: {e}")
            return None

    def retrieve_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
        perspective_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve chunks with perspective metadata filtering.

        Args:
            question: User question
            domain: Optional domain filter
            perspective_filter: Optional list of perspective types to include

        Returns:
            List of chunks with perspective metadata
        """
        if self.collection is None:
            self.logger.error("ChromaDB collection not initialized")
            return []

        try:
            where_filter = None
            if domain or perspective_filter:
                conditions = []
                if domain:
                    conditions.append({"domain_tags": {"$contains": domain}})
                if perspective_filter:
                    if len(perspective_filter) == 1:
                        conditions.append({"perspective_type": perspective_filter[0]})
                    else:
                        conditions.append(
                            {"perspective_type": {"$in": perspective_filter}}
                        )
                if len(conditions) == 1:
                    where_filter = conditions[0]
                elif conditions:
                    where_filter = {"$and": conditions}

            results = self.collection.query(
                query_texts=[question],
                n_results=self.retrieval_top_k * 2,
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )

            chunks = []
            if results and results["documents"] and len(results["documents"]) > 0:
                documents = results["documents"][0]
                metadatas = results["metadatas"][0] if results["metadatas"] else []
                distances = results["distances"][0] if results["distances"] else []

                for idx, doc in enumerate(documents):
                    metadata = metadatas[idx] if idx < len(metadatas) else {}
                    distance = distances[idx] if idx < len(distances) else 1.0
                    similarity = 1.0 - distance

                    chunk = {
                        "content": doc,
                        "metadata": metadata,
                        "similarity": similarity,
                        "chunk_id": metadata.get("chunk_id", f"chunk_{idx}"),
                    }

                    if "perspective_type" not in metadata:
                        chunk["perspective_type"] = "unclassified"
                    else:
                        chunk["perspective_type"] = metadata["perspective_type"]

                    chunks.append(chunk)

            self.logger.info(
                f"Retrieved {len(chunks)} chunks with perspective filtering"
            )
            return chunks

        except Exception as e:
            self.logger.error(f"Error in retrieve_with_perspectives: {e}")
            return self.retrieve_context(question)

    def _group_by_perspective(
        self, chunks: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group chunks by perspective type.

        Args:
            chunks: List of chunks with perspective metadata

        Returns:
            Dictionary mapping perspective type to list of chunks
        """
        grouped: Dict[str, List[Dict[str, Any]]] = {
            PerspectiveType.PRO.value: [],
            PerspectiveType.CON.value: [],
            PerspectiveType.NEUTRAL.value: [],
            PerspectiveType.VIEWPOINT_A.value: [],
            PerspectiveType.VIEWPOINT_B.value: [],
            "unclassified": [],
        }

        for chunk in chunks:
            perspective = chunk.get(
                "perspective_type",
                chunk.get("metadata", {}).get("perspective_type", "unclassified"),
            )
            if perspective in grouped:
                grouped[perspective].append(chunk)
            else:
                grouped["unclassified"].append(chunk)

        return {k: v for k, v in grouped.items() if v}

    def _build_synthesis_prompt(
        self,
        question: str,
        grouped_perspectives: Dict[str, List[Dict[str, Any]]],
        conflicts: List[Any],
    ) -> str:
        """
        Build prompt for multi-perspective synthesis.

        Args:
            question: User question
            grouped_perspectives: Chunks grouped by perspective
            conflicts: Detected conflict clusters

        Returns:
            Formatted prompt string
        """
        context_parts = []

        for perspective_type, chunks in grouped_perspectives.items():
            if not chunks:
                continue

            context_parts.append(f"\n=== {perspective_type.upper()} PERSPECTIVE ===")
            for idx, chunk in enumerate(chunks[:3], 1):
                content = chunk.get("content", chunk.get("page_content", ""))
                source = chunk.get("metadata", {}).get("source_file", "Unknown")
                context_parts.append(f"[{perspective_type} {idx}, Source: {source}]")
                context_parts.append(content[:500])

        if conflicts:
            context_parts.append("\n=== IDENTIFIED CONFLICTS ===")
            for conflict in conflicts[:3]:
                context_parts.append(
                    f"- Topic: {conflict.topic} (Pro: {len(conflict.pro_chunks)}, Con: {len(conflict.con_chunks)})"
                )

        context = "\n".join(context_parts)

        prompt = f"""You are a balanced AI assistant providing multi-perspective analysis.

INSTRUCTIONS:
1. Synthesize the different perspectives provided below
2. Acknowledge conflicting viewpoints where they exist
3. Present a balanced view without taking sides
4. Cite sources for each perspective
5. If perspectives conflict, explain both sides fairly

CONTEXT WITH MULTIPLE PERSPECTIVES:
{context}

QUESTION: {question}

Provide a balanced synthesis that acknowledges different viewpoints:

SYNTHESIS:"""

        return prompt

    def ask_question_with_perspectives(
        self,
        question: str,
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Answer a question with multi-perspective analysis.

        This method provides a richer response that includes:
        - Synthesis answer acknowledging different viewpoints
        - Chunks grouped by perspective (pro/con/neutral)
        - Detected conflicts between perspectives
        - Confidence scores per perspective

        Args:
            question: User question
            domain: Optional domain filter

        Returns:
            Dictionary with synthesis, perspectives, conflicts, and confidences
        """
        if not self.perspectives_enabled or not PERSPECTIVE_AVAILABLE:
            result = self.ask_question(question)
            return {
                **result,
                "perspectives": {},
                "conflicts": [],
                "confidences": {},
                "dominant_perspective": "neutral",
                "has_conflicts": False,
            }

        try:
            start_time = time.time()

            retrieved_chunks = self.retrieve_with_perspectives(question, domain)

            if not retrieved_chunks:
                return {
                    "question": question,
                    "synthesis": "I don't have enough information to provide a multi-perspective analysis.",
                    "perspectives": {},
                    "conflicts": [],
                    "confidences": {},
                    "sources": [],
                    "chunks_used": 0,
                    "success": True,
                    "has_conflicts": False,
                    "dominant_perspective": "neutral",
                }

            relevant_chunks = filter_retrieved_chunks(question, retrieved_chunks)

            if not relevant_chunks:
                relevant_chunks = retrieved_chunks[:5]

            grouped_perspectives = self._group_by_perspective(relevant_chunks)

            conflicts = []
            if (
                len(grouped_perspectives.get(PerspectiveType.PRO.value, [])) > 0
                and len(grouped_perspectives.get(PerspectiveType.CON.value, [])) > 0
            ):
                conflicts = self._detect_conflicts_simple(
                    grouped_perspectives, question
                )

            confidences = {}
            for perspective_type, chunks in grouped_perspectives.items():
                if chunks and self.confidence_calculator:
                    avg_similarity = sum(
                        c.get("similarity", 0.5) for c in chunks
                    ) / len(chunks)
                    source_type = (
                        chunks[0].get("metadata", {}).get("source_type", "unknown")
                    )
                    confidences[perspective_type] = (
                        self.confidence_calculator.calculate(
                            vector_similarity=avg_similarity,
                            source_type=source_type,
                            extraction_quality=0.8,
                            perspective_clarity=0.7,
                        )
                    )
                elif chunks:
                    avg_similarity = sum(
                        c.get("similarity", 0.5) for c in chunks
                    ) / len(chunks)
                    confidences[perspective_type] = avg_similarity

            synthesis_prompt = self._build_synthesis_prompt(
                question, grouped_perspectives, conflicts
            )
            synthesis = self.generate_answer(synthesis_prompt)

            sources = []
            for chunk in relevant_chunks:
                metadata = chunk.get("metadata", {})
                source_info = {
                    "file": metadata.get("source_file", "Unknown"),
                    "page": metadata.get("page_number", "Unknown"),
                    "similarity": chunk.get("similarity", 0.0),
                    "perspective": chunk.get("perspective_type", "unclassified"),
                }
                if source_info not in sources:
                    sources.append(source_info)

            dominant_perspective = "neutral"
            if confidences:
                dominant_perspective = max(confidences.items(), key=lambda x: x[1])[0]

            elapsed_time = time.time() - start_time

            response = MultiPerspectiveResponse(
                question=question,
                synthesis=synthesis,
                perspectives={
                    k: [
                        {
                            "content": c.get("content", ""),
                            "source": c.get("metadata", {}).get(
                                "source_file", "Unknown"
                            ),
                            "confidence": c.get("similarity", 0.5),
                        }
                        for c in chunks
                    ]
                    for k, chunks in grouped_perspectives.items()
                },
                conflicts=conflicts,
                confidences=confidences,
                sources=sources,
                metadata={
                    "chunks_used": len(relevant_chunks),
                    "processing_time": elapsed_time,
                    "domain": domain,
                },
            )

            return response.to_dict()

        except Exception as e:
            error_msg = f"Error in ask_question_with_perspectives: {e}"
            self.logger.error(error_msg)
            return {
                "question": question,
                "synthesis": f"Error: {error_msg}",
                "perspectives": {},
                "conflicts": [],
                "confidences": {},
                "sources": [],
                "chunks_used": 0,
                "success": False,
                "has_conflicts": False,
                "dominant_perspective": "neutral",
            }

    def _detect_conflicts_simple(
        self,
        grouped_perspectives: Dict[str, List[Dict[str, Any]]],
        question: str,
    ) -> List[Any]:
        """
        Simple conflict detection based on opposing perspectives.

        Args:
            grouped_perspectives: Chunks grouped by perspective
            question: The original question

        Returns:
            List of ConflictCluster objects
        """
        conflicts = []

        pro_chunks = grouped_perspectives.get(PerspectiveType.PRO.value, [])
        con_chunks = grouped_perspectives.get(PerspectiveType.CON.value, [])

        if not pro_chunks or not con_chunks:
            return conflicts

        try:
            from src.perspective.models import ConflictCluster
            import hashlib

            pro_ids = [c.get("chunk_id", str(i)) for i, c in enumerate(pro_chunks)]
            con_ids = [c.get("chunk_id", str(i)) for i, c in enumerate(con_chunks)]

            cluster_id = hashlib.sha256(f"{question}_conflict".encode()).hexdigest()[
                :12
            ]

            conflict = ConflictCluster(
                cluster_id=f"conflict_{cluster_id}",
                topic=question[:100],
                domain="general",
                pro_chunks=pro_ids,
                con_chunks=con_ids,
                pro_strength=len(pro_chunks) / (len(pro_chunks) + len(con_chunks)),
                con_strength=len(con_chunks) / (len(pro_chunks) + len(con_chunks)),
            )
            conflict.calculate_consensus()
            conflicts.append(conflict)

        except Exception as e:
            self.logger.warning(f"Failed to create conflict cluster: {e}")

        return conflicts

    def format_perspective_response(self, result: Dict[str, Any]) -> str:
        """
        Format multi-perspective response for display.

        Args:
            result: Result from ask_question_with_perspectives

        Returns:
            Formatted string for display
        """
        output = []

        output.append("MULTI-PERSPECTIVE ANALYSIS")
        output.append("=" * 60)
        output.append(result.get("synthesis", "No synthesis available"))
        output.append("")

        perspectives = result.get("perspectives", {})
        if perspectives:
            output.append("PERSPECTIVES:")
            output.append("-" * 60)
            for perspective_type, chunks in perspectives.items():
                if chunks:
                    output.append(f"\n{perspective_type.upper()}:")
                    for i, chunk in enumerate(chunks[:2], 1):
                        output.append(f"  {i}. {chunk.get('source', 'Unknown')}")
            output.append("")

        conflicts = result.get("conflicts", [])
        if conflicts:
            output.append("⚠️  DETECTED CONFLICTS:")
            output.append("-" * 60)
            for conflict in conflicts:
                topic = conflict.get("topic", "Unknown")
                consensus = conflict.get("consensus_score", 0.5)
                output.append(f"  • {topic} (Consensus: {consensus:.0%})")
            output.append("")

        confidences = result.get("confidences", {})
        if confidences:
            output.append("CONFIDENCE BY PERSPECTIVE:")
            output.append("-" * 60)
            for perspective, confidence in sorted(
                confidences.items(), key=lambda x: x[1], reverse=True
            ):
                bar = "█" * int(confidence * 10)
                output.append(f"  {perspective:12} {bar} {confidence:.0%}")
            output.append("")

        output.append(f"Chunks analyzed: {result.get('chunks_used', 0)}")

        return "\n".join(output)


def create_chat_engine(
    config: Dict[str, Any], logger: logging.Logger
) -> Optional[ChatEngine]:
    """
    Create and set up a ready-to-use chat engine.

    This is a convenience function that creates a ChatEngine and initializes it
    in one step. It handles errors gracefully and returns None if something fails.

    Use this instead of manually creating and initializing the engine.

    Args:
        config: Configuration dictionary (from config.yaml)
        logger: Logger instance for recording events

    Returns:
        Fully initialized ChatEngine ready to answer questions,
        or None if initialization failed

    Example:
        >>> from src.utils import load_config, setup_logging_advanced
        >>> config = load_config()
        >>> logger = setup_logging_advanced(config)
        >>> engine = create_chat_engine(config, logger)
        >>> if engine:
        ...     result = engine.ask_question("What is AI?")
        ...     print(result['answer'])
    """
    try:
        engine = ChatEngine(config, logger)

        if engine.initialize():
            return engine
        else:
            return None

    except Exception as e:
        logger.error(f"Error creating ChatEngine: {e}")
        return None


if __name__ == "__main__":
    # Test chat engine
    print("Testing Chat Engine...")

    from src.utils import load_config, setup_logging_advanced

    # Load config
    config = load_config()
    logger = setup_logging_advanced(config)

    # Create engine
    engine = create_chat_engine(config, logger)

    if engine:
        print("[PASS] Chat engine created successfully")

        # Test question
        test_question = "What is this document about?"
        print(f"\nTest question: {test_question}")

        result = engine.ask_question(test_question)
        print(engine.format_response(result))
    else:
        print("✗ Failed to create chat engine")
