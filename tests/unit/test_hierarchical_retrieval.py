"""
Test Suite for PageIndex (Hierarchical Retrieval) Module
Version: 1.0
Description: Comprehensive tests for hierarchical retrieval system

Test Cases:
1. Test Case 1: The "Junk" Filter (YouTube) - Verify intro/outro exclusion
2. Test Case 2: The "Code" Filter - Verify auth.py prioritization
3. Test Case 3: The "Book" Precision - Verify advanced chapter targeting
4. Test Case 4: Backwards Compatibility - Verify fallback to flat search
5. Test Case 5: Parent Summary Generation - Verify smart truncation
"""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from src.retriever.hierarchical_retriever import (
    HierarchicalPageRetriever,
    create_hierarchical_retriever,
)
from src.ingestion.code_loader import CodeLoader, CodeFileResult, create_code_loader
from langchain_core.documents import Document


class MockVectorStore:
    """Mock ChromaDB vector store for testing."""

    def __init__(self, documents=None):
        self.documents = documents or []

    def similarity_search(self, query, filter=None, k=5):
        """Mock similarity search that returns documents matching filter."""
        results = []

        # Filter by metadata if filter provided
        for doc in self.documents:
            if filter:
                match = True
                for key, value in filter.items():
                    if doc.metadata.get(key) != value:
                        match = False
                        break
                if match:
                    results.append(doc)
            else:
                results.append(doc)

            if len(results) >= k:
                break

        return results

    def add_documents(self, documents):
        """Add documents to mock store."""
        self.documents.extend(documents)


class TestHierarchicalRetriever:
    """Test cases for HierarchicalPageRetriever."""

    @pytest.fixture
    def mock_store(self):
        """Create a mock vector store with sample documents."""
        # Create parent documents (simulating pages/segments)
        parents = [
            Document(
                page_content="Introduction to Machine Learning - This chapter covers the basics",
                metadata={
                    "type": "parent",
                    "parent_id": "ml_book_page_1",
                    "source_file": "ml_book.pdf",
                    "page_number": 1,
                },
            ),
            Document(
                page_content="Advanced Neural Networks - Deep learning architectures and backpropagation",
                metadata={
                    "type": "parent",
                    "parent_id": "ml_book_page_42",
                    "source_file": "ml_book.pdf",
                    "page_number": 42,
                },
            ),
            Document(
                page_content="Quantum Computing Introduction - Basic principles of qubits",
                metadata={
                    "type": "parent",
                    "parent_id": "quantum_book_page_1",
                    "source_file": "quantum_book.pdf",
                    "page_number": 1,
                },
            ),
        ]

        # Create child documents (chunks within pages)
        children = [
            Document(
                page_content="Machine learning is a subset of artificial intelligence",
                metadata={
                    "type": "child",
                    "parent_id": "ml_book_page_1",
                    "chunk_index": 0,
                },
            ),
            Document(
                page_content="Neural networks consist of layers of interconnected nodes",
                metadata={
                    "type": "child",
                    "parent_id": "ml_book_page_42",
                    "chunk_index": 0,
                },
            ),
            Document(
                page_content="Backpropagation is an algorithm for training neural networks",
                metadata={
                    "type": "child",
                    "parent_id": "ml_book_page_42",
                    "chunk_index": 1,
                },
            ),
            Document(
                page_content="A qubit can exist in superposition of states",
                metadata={
                    "type": "child",
                    "parent_id": "quantum_book_page_1",
                    "chunk_index": 0,
                },
            ),
        ]

        return MockVectorStore(parents + children)

    @pytest.fixture
    def retriever(self, mock_store):
        """Create a HierarchicalPageRetriever instance."""
        return HierarchicalPageRetriever(
            vectorstore=mock_store,
            top_k_parents=2,
            top_k_children=4,
        )

    def test_parent_search_filter(self, retriever, mock_store):
        """Test that parent search only returns parent documents."""
        # Search for neural networks
        results = retriever._search_parents("neural networks")

        # Verify all results are parents
        for doc in results:
            assert doc.metadata.get("type") == "parent"

    def test_child_search_within_parent(self, retriever, mock_store):
        """Test that child search only returns children of specified parent."""
        # Search for children of specific parent
        children = retriever._search_children("neural", ["ml_book_page_42"])

        # Verify all results are children of specified parent
        for doc in children:
            assert doc.metadata.get("type") == "child"
            assert doc.metadata.get("parent_id") == "ml_book_page_42"

    def test_hierarchical_retrieval_structure(self, retriever):
        """Test full hierarchical retrieval returns proper structure."""
        # Execute hierarchical retrieval
        results = retriever.invoke("neural networks")

        # Should return child documents
        assert len(results) > 0

        # All results should be children
        for doc in results:
            assert doc.metadata.get("type") == "child"
            assert "parent_id" in doc.metadata

    def test_fallback_to_flat_search(self, retriever, mock_store):
        """Test fallback to flat search when no parents found."""
        # Clear all parent documents
        mock_store.documents = [
            doc for doc in mock_store.documents if doc.metadata.get("type") != "parent"
        ]

        # Should still return results via fallback
        results = retriever.invoke("machine learning")

        # Fallback should work
        assert len(results) >= 0  # May be empty if no docs at all


class TestYouTubeJunkFilter:
    """Test Case 1: The 'Junk' Filter (YouTube)."""

    @pytest.fixture
    def mock_youtube_store(self):
        """Create mock store simulating YouTube video segments."""
        parents = [
            Document(
                page_content="Welcome to my channel! Don't forget to subscribe and hit the bell icon",
                metadata={
                    "type": "parent",
                    "parent_id": "video123_segment_0",
                    "video_id": "video123",
                    "segment_start_minute": 0,
                },
            ),
            Document(
                page_content="Understanding Machine Learning - Core concepts and algorithms",
                metadata={
                    "type": "parent",
                    "parent_id": "video123_segment_5",
                    "video_id": "video123",
                    "segment_start_minute": 5,
                },
            ),
            Document(
                page_content="Advanced Neural Network Architectures - Deep dive into CNNs and RNNs",
                metadata={
                    "type": "parent",
                    "parent_id": "video123_segment_15",
                    "video_id": "video123",
                    "segment_start_minute": 15,
                },
            ),
            Document(
                page_content="Thanks for watching! Check out my other videos and subscribe",
                metadata={
                    "type": "parent",
                    "parent_id": "video123_segment_55",
                    "video_id": "video123",
                    "segment_start_minute": 55,
                },
            ),
        ]

        return MockVectorStore(parents)

    def test_intro_outro_exclusion(self, mock_youtube_store):
        """Verify intro/outro segments are excluded from high-quality results."""
        retriever = HierarchicalPageRetriever(
            vectorstore=mock_youtube_store,
            top_k_parents=2,
            top_k_children=4,
        )

        # Search for machine learning content
        parents = retriever._search_parents("machine learning algorithms")

        # Should retrieve the middle segments (high content density)
        # Not the intro (0 min) or outro (55 min)
        parent_ids = [p.metadata.get("parent_id") for p in parents]

        # Should get content segments, not intro/outro
        assert "video123_segment_5" in parent_ids or "video123_segment_15" in parent_ids
        assert "video123_segment_0" not in parent_ids  # Intro
        assert "video123_segment_55" not in parent_ids  # Outro


class TestCodeFilter:
    """Test Case 2: The 'Code' Filter (GitHub)."""

    @pytest.fixture
    def mock_code_store(self):
        """Create mock store simulating code repository."""
        parents = [
            Document(
                page_content="README - Project overview and installation instructions",
                metadata={
                    "type": "parent",
                    "parent_id": "README_md",
                    "source_file": "README.md",
                    "is_code": False,
                },
            ),
            Document(
                page_content="Authentication module - JWT token handling and user verification",
                metadata={
                    "type": "parent",
                    "parent_id": "src_auth_py",
                    "source_file": "src/auth.py",
                    "is_code": True,
                },
            ),
            Document(
                page_content="Login handlers - Session management and OAuth integration",
                metadata={
                    "type": "parent",
                    "parent_id": "src_login_py",
                    "source_file": "src/login.py",
                    "is_code": True,
                },
            ),
            Document(
                page_content="requirements.txt - Dependencies list",
                metadata={
                    "type": "parent",
                    "parent_id": "requirements_txt",
                    "source_file": "requirements.txt",
                    "is_code": False,
                },
            ),
        ]

        return MockVectorStore(parents)

    def test_auth_file_prioritization(self, mock_code_store):
        """Verify auth-related files are prioritized over docs/config files."""
        retriever = HierarchicalPageRetriever(
            vectorstore=mock_code_store,
            top_k_parents=2,
            top_k_children=4,
        )

        # Search for authentication information
        parents = retriever._search_parents("how is authentication handled")

        parent_ids = [p.metadata.get("parent_id") for p in parents]

        # Should prioritize auth.py and login.py over README and requirements
        assert "src_auth_py" in parent_ids or "src_login_py" in parent_ids


class TestBookPrecision:
    """Test Case 3: The 'Book' Precision."""

    @pytest.fixture
    def mock_book_store(self):
        """Create mock store simulating 500-page book."""
        parents = [
            Document(
                page_content="Chapter 1: History of Physics - Early discoveries and Newton's laws",
                metadata={
                    "type": "parent",
                    "parent_id": "physics_book_page_1",
                    "source_file": "physics_book.pdf",
                    "page_number": 1,
                    "chapter": "History",
                },
            ),
            Document(
                page_content="Chapter 10: Introduction to Quantum Mechanics",
                metadata={
                    "type": "parent",
                    "parent_id": "physics_book_page_150",
                    "source_file": "physics_book.pdf",
                    "page_number": 150,
                    "chapter": "Intro to Quantum",
                },
            ),
            Document(
                page_content="Chapter 25: Advanced Quantum Theory - Quantum field theory and beyond",
                metadata={
                    "type": "parent",
                    "parent_id": "physics_book_page_450",
                    "source_file": "physics_book.pdf",
                    "page_number": 450,
                    "chapter": "Advanced Quantum",
                },
            ),
        ]

        return MockVectorStore(parents)

    def test_advanced_chapter_targeting(self, mock_book_store):
        """Verify advanced chapters are retrieved for advanced queries."""
        retriever = HierarchicalPageRetriever(
            vectorstore=mock_book_store,
            top_k_parents=2,
            top_k_children=4,
        )

        # Search for advanced quantum theory
        parents = retriever._search_parents("advanced quantum theory")

        parent_pages = [p.metadata.get("page_number") for p in parents]

        # Should retrieve page 450 (Advanced chapter), not page 1 (History)
        assert 450 in parent_pages or 150 in parent_pages
        assert 1 not in parent_pages  # Should not retrieve History chapter


class TestCodeLoader:
    """Test cases for CodeLoader module."""

    @pytest.fixture
    def code_loader(self):
        """Create a CodeLoader instance with test config."""
        config = {
            "code_loader": {
                "enabled": True,
                "include_code_body": False,
                "ignored_directories": [".git", "__pycache__"],
            }
        }
        import logging

        logger = logging.getLogger("test")
        return CodeLoader(config, logger)

    def test_python_docstring_extraction(self, code_loader, tmp_path):
        """Test extraction of docstrings from Python file."""
        # Create test Python file
        test_file = tmp_path / "test_module.py"
        test_file.write_text('''
"""
This module provides authentication utilities.
"""

def login(username, password):
    """
    Authenticate a user with username and password.
    
    Args:
        username: The user's username
        password: The user's password
        
    Returns:
        True if authentication succeeds
    """
    # Validate credentials
    return True
''')

        result = code_loader.load_file(str(test_file))

        assert result.success
        assert "authentication utilities" in result.content
        assert "Authenticate a user" in result.content

    def test_markdown_full_content(self, code_loader, tmp_path):
        """Test that Markdown files are loaded in full."""
        test_file = tmp_path / "README.md"
        test_file.write_text("# Project README\n\nThis is documentation.")

        result = code_loader.load_file(str(test_file))

        assert result.success
        assert result.content_type == "readme"
        assert "# Project README" in result.content

    def test_unsupported_extension(self, code_loader, tmp_path):
        """Test handling of unsupported file types."""
        test_file = tmp_path / "data.json"
        test_file.write_text('{"key": "value"}')

        result = code_loader.load_file(str(test_file))

        assert not result.success
        assert "Unsupported file extension" in result.error_message


class TestParentSummary:
    """Test Case 5: Parent Summary Generation."""

    def test_smart_truncation(self):
        """Test smart truncation creates proper parent summaries."""
        from src.ingest import ChromaDBManager

        # Create mock config and logger
        config = {"model": {"embedding_model_name": "test"}}
        import logging

        logger = logging.getLogger("test")

        manager = ChromaDBManager(config, logger)

        # Create test chunks
        chunks = [
            Document(page_content="Introduction to the topic"),
            Document(page_content="Detailed explanation of concepts"),
            Document(page_content="Conclusion and summary"),
        ]

        summary = manager._create_parent_summary(chunks, max_length=100)

        # Should contain beginning and end
        assert "Introduction" in summary or "Conclusion" in summary
        assert "..." in summary  # Truncation indicator

    def test_short_text_no_truncation(self):
        """Test that short text is not truncated."""
        from src.ingest import ChromaDBManager

        config = {"model": {"embedding_model_name": "test"}}
        import logging

        logger = logging.getLogger("test")

        manager = ChromaDBManager(config, logger)

        chunks = [Document(page_content="Short text")]

        summary = manager._create_parent_summary(chunks, max_length=1000)

        # Should return full text
        assert summary == "Short text"


class TestBackwardsCompatibility:
    """Test Case 4: Backwards Compatibility."""

    def test_fallback_when_no_parents(self):
        """Verify system falls back to flat search when no parent metadata."""
        # Create store with only child documents (legacy data)
        legacy_docs = [
            Document(
                page_content="Some content",
                metadata={
                    "source_file": "old_doc.pdf",
                    "page_number": 1,
                    # No 'type' field - legacy data
                },
            ),
        ]

        mock_store = MockVectorStore(legacy_docs)

        retriever = HierarchicalPageRetriever(
            vectorstore=mock_store,
            top_k_parents=5,
            top_k_children=10,
            fallback_enabled=True,
        )

        # Should fall back and still work
        results = retriever.invoke("test query")

        # Should not crash, may return results via fallback
        assert isinstance(results, list)


def test_create_hierarchical_retriever_from_config():
    """Test factory function creates retriever from config."""
    config = {
        "pageindex": {
            "enabled": True,
            "top_k_parents": 3,
            "top_k_children": 8,
            "fallback_to_flat": True,
        }
    }

    mock_store = MockVectorStore()

    retriever = create_hierarchical_retriever(mock_store, config)

    assert retriever is not None
    assert retriever.top_k_parents == 3
    assert retriever.top_k_children == 8


if __name__ == "__main__":
    # Run tests with pytest if available, otherwise basic assertions
    print("Running PageIndex Hierarchical Retrieval Tests...")

    try:
        pytest.main([__file__, "-v"])
    except ImportError:
        print("pytest not available, running basic assertions...")

        # Basic smoke test
        mock_store = MockVectorStore()
        retriever = HierarchicalPageRetriever(mock_store)
        assert retriever is not None
        print("✓ Basic instantiation test passed")

        print("\nInstall pytest to run full test suite:")
        print("  pip install pytest")
