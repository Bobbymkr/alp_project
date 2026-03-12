import pytest
from unittest.mock import MagicMock, patch

@pytest.fixture(autouse=False)
def mock_llm_pipeline():
    """Mocks the HuggingFace transformers pipeline to avoid model downloads in tests."""
    with patch("transformers.pipeline") as mock_pipe:
        mock_pipe.return_value = lambda prompt, **kwargs: [{"generated_text": f"{prompt} [MOCKED]"}]
        yield mock_pipe

@pytest.fixture(autouse=False)
def mock_chromadb(tmp_path):
    """Mocks ChromaDB PersistentClient with an in-memory stub."""
    with patch("chromadb.PersistentClient") as mock_client:
        collection = MagicMock()
        collection.count.return_value = 5
        collection.query.return_value = {
            "documents": [["Mocked document content"]],
            "metadatas": [[{"source_file": "test.pdf", "page_number": 1}]],
            "distances": [[0.1]],
        }
        mock_client.return_value.get_collection.return_value = collection
        yield mock_client

@pytest.fixture(autouse=False)  
def mock_generator():
    """Mocks the Generator component in chat_engine."""
    with patch("src.chat.generator.Generator.initialize", return_value=True), \
         patch("src.chat.generator.Generator.generate_answer", return_value="Mocked answer"):
        yield
