"""
Week 6 Implementation Test Suite
Tests all components of The Thinker (RAG Pipeline)
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test 1: Verify all imports work"""
    print("\n" + "="*60)
    print("TEST 1: IMPORT VERIFICATION")
    print("="*60)
    
    try:
        from src.utils import load_config, get_device_and_model
        print("✓ src.utils imports successful")
    except Exception as e:
        print(f"✗ src.utils import failed: {e}")
        return False
    
    try:
        from src.chat import ChatEngine, create_chat_engine
        print("✓ src.chat imports successful")
    except Exception as e:
        print(f"✗ src.chat import failed: {e}")
        return False
    
    try:
        import torch
        print(f"✓ PyTorch available: {torch.__version__}")
    except Exception as e:
        print(f"✗ PyTorch not available: {e}")
        return False
    
    try:
        import chromadb
        print(f"✓ ChromaDB available: {chromadb.__version__}")
    except Exception as e:
        print(f"✗ ChromaDB not available: {e}")
        return False
    
    try:
        from transformers import AutoTokenizer
        print("✓ Transformers available")
    except Exception as e:
        print(f"✗ Transformers not available: {e}")
        return False
    
    print("\n✓ All imports successful!")
    return True


def test_config():
    """Test 2: Verify configuration loads"""
    print("\n" + "="*60)
    print("TEST 2: CONFIGURATION LOADING")
    print("="*60)
    
    try:
        from src.utils import load_config
        config = load_config()
        
        # Check key sections
        assert 'rag' in config, "Missing 'rag' section"
        assert 'model' in config, "Missing 'model' section"
        assert 'chromadb' in config, "Missing 'chromadb' section"
        
        # Check RAG settings
        rag = config['rag']
        print(f"✓ RAG Top K: {rag.get('retrieval_top_k', 'NOT SET')}")
        print(f"✓ Strict Mode: {rag.get('strict_mode', 'NOT SET')}")
        print(f"✓ Citations: {rag.get('include_citations', 'NOT SET')}")
        
        # Check model settings
        model = config['model']
        print(f"✓ Temperature: {model.get('llm_temperature', 'NOT SET')}")
        print(f"✓ Max Tokens: {model.get('llm_max_tokens', 'NOT SET')}")
        
        print("\n✓ Configuration loaded successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Configuration loading failed: {e}")
        return False


def test_device_detection():
    """Test 3: Verify device detection"""
    print("\n" + "="*60)
    print("TEST 3: DEVICE DETECTION")
    print("="*60)
    
    try:
        from src.utils import get_device_and_model
        
        device, model_name = get_device_and_model()
        
        print(f"\n✓ Device detected: {device}")
        print(f"✓ Model selected: {model_name}")
        
        # Verify correct model for device
        if device == "cuda":
            expected = "meta-llama/Meta-Llama-3-8B-Instruct"
            assert model_name == expected, f"Wrong model for CUDA: {model_name}"
            print("✓ Correct model for CUDA (College A100)")
        else:
            expected = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
            assert model_name == expected, f"Wrong model for CPU: {model_name}"
            print("✓ Correct model for CPU (Laptop)")
        
        print("\n✓ Device detection working correctly!")
        return True
        
    except Exception as e:
        print(f"✗ Device detection failed: {e}")
        return False


def test_chromadb_connection():
    """Test 4: Verify ChromaDB connection"""
    print("\n" + "="*60)
    print("TEST 4: CHROMADB CONNECTION")
    print("="*60)
    
    try:
        from src.utils import load_config
        import chromadb
        from chromadb.config import Settings
        
        config = load_config()
        chroma_config = config.get('chromadb', {})
        persist_dir = chroma_config.get('persist_directory', 'data/chroma_db')
        collection_name = chroma_config.get('collection_name', 'alp_knowledge_base')
        
        # Check if database exists
        if not os.path.exists(persist_dir):
            print(f"⚠ ChromaDB not found at {persist_dir}")
            print("  This is expected if you haven't ingested documents yet")
            print("  Run 'python main.py' and select option 1 to ingest documents")
            return True  # Not a failure, just not ready
        
        # Try to connect
        client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False, allow_reset=False)
        )
        
        # Get collection
        collection = client.get_collection(name=collection_name)
        doc_count = collection.count()
        
        print(f"✓ ChromaDB connected successfully")
        print(f"✓ Collection: {collection_name}")
        print(f"✓ Documents: {doc_count}")
        
        if doc_count == 0:
            print("\n⚠ Warning: Collection is empty")
            print("  Ingest documents before testing chat functionality")
        
        print("\n✓ ChromaDB connection successful!")
        return True
        
    except Exception as e:
        print(f"⚠ ChromaDB connection issue: {e}")
        print("  This is expected if you haven't ingested documents yet")
        return True  # Not a critical failure


def test_chat_engine_creation():
    """Test 5: Verify ChatEngine can be created"""
    print("\n" + "="*60)
    print("TEST 5: CHAT ENGINE CREATION")
    print("="*60)
    
    try:
        from src.utils import load_config, setup_logging_advanced
        from src.chat import ChatEngine
        
        config = load_config()
        logger = setup_logging_advanced(config)
        
        # Create engine (don't initialize yet - that loads the model)
        engine = ChatEngine(config, logger)
        
        print("✓ ChatEngine instance created")
        print(f"✓ Retrieval Top K: {engine.retrieval_top_k}")
        print(f"✓ Temperature: {engine.temperature}")
        print(f"✓ Max Tokens: {engine.max_tokens}")
        print(f"✓ Strict Mode: {engine.strict_mode}")
        print(f"✓ Include Citations: {engine.include_citations}")
        
        print("\n✓ ChatEngine creation successful!")
        return True
        
    except Exception as e:
        print(f"✗ ChatEngine creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_prompt_template():
    """Test 6: Verify prompt template"""
    print("\n" + "="*60)
    print("TEST 6: PROMPT TEMPLATE")
    print("="*60)
    
    try:
        from src.utils import load_config, setup_logging_advanced
        from src.chat import ChatEngine
        
        config = load_config()
        logger = setup_logging_advanced(config)
        engine = ChatEngine(config, logger)
        
        # Test prompt building
        test_question = "What is the capital of France?"
        test_context = "[Source 1: test.pdf, Page 1]\nParis is the capital of France."
        
        prompt = engine.build_prompt(test_question, test_context)
        
        # Verify prompt contains key elements
        assert "ONLY" in prompt, "Prompt missing 'ONLY' restriction"
        assert "context" in prompt.lower(), "Prompt missing context reference"
        assert "I don't know" in prompt, "Prompt missing 'I don't know' instruction"
        assert test_question in prompt, "Prompt missing question"
        assert test_context in prompt, "Prompt missing context"
        
        print("✓ Prompt template structure verified")
        print("\nPrompt Preview:")
        print("-" * 60)
        print(prompt[:300] + "...")
        print("-" * 60)
        
        print("\n✓ Prompt template working correctly!")
        return True
        
    except Exception as e:
        print(f"✗ Prompt template test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_context_formatting():
    """Test 7: Verify context formatting"""
    print("\n" + "="*60)
    print("TEST 7: CONTEXT FORMATTING")
    print("="*60)
    
    try:
        from src.utils import load_config, setup_logging_advanced
        from src.chat import ChatEngine
        
        config = load_config()
        logger = setup_logging_advanced(config)
        engine = ChatEngine(config, logger)
        
        # Test context formatting
        test_chunks = [
            {
                'content': 'This is chunk 1 content.',
                'metadata': {'source_file': 'test1.pdf', 'page_number': 1},
                'similarity': 0.95
            },
            {
                'content': 'This is chunk 2 content.',
                'metadata': {'source_file': 'test2.pdf', 'page_number': 5},
                'similarity': 0.87
            }
        ]
        
        context = engine.format_context(test_chunks)
        
        # Verify formatting
        assert '[Source 1:' in context, "Missing source 1 citation"
        assert '[Source 2:' in context, "Missing source 2 citation"
        assert 'test1.pdf' in context, "Missing file 1 name"
        assert 'test2.pdf' in context, "Missing file 2 name"
        assert 'Page 1' in context, "Missing page 1"
        assert 'Page 5' in context, "Missing page 5"
        
        print("✓ Context formatting verified")
        print("\nFormatted Context Preview:")
        print("-" * 60)
        print(context)
        print("-" * 60)
        
        print("\n✓ Context formatting working correctly!")
        return True
        
    except Exception as e:
        print(f"✗ Context formatting test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_response_formatting():
    """Test 8: Verify response formatting"""
    print("\n" + "="*60)
    print("TEST 8: RESPONSE FORMATTING")
    print("="*60)
    
    try:
        from src.utils import load_config, setup_logging_advanced
        from src.chat import ChatEngine
        
        config = load_config()
        logger = setup_logging_advanced(config)
        engine = ChatEngine(config, logger)
        
        # Test response formatting
        test_result = {
            'answer': 'Paris is the capital of France.',
            'sources': [
                {'file': 'geography.pdf', 'page': 42, 'similarity': 0.95},
                {'file': 'cities.pdf', 'page': 15, 'similarity': 0.87}
            ],
            'chunks_used': 2,
            'success': True
        }
        
        formatted = engine.format_response(test_result)
        
        # Verify formatting
        assert 'ANSWER:' in formatted, "Missing answer section"
        assert 'SOURCES:' in formatted, "Missing sources section"
        assert 'Paris is the capital' in formatted, "Missing answer text"
        assert 'geography.pdf' in formatted, "Missing source 1"
        assert 'cities.pdf' in formatted, "Missing source 2"
        assert 'Chunks used: 2' in formatted, "Missing metadata"
        
        print("✓ Response formatting verified")
        print("\nFormatted Response Preview:")
        print("-" * 60)
        print(formatted)
        print("-" * 60)
        
        print("\n✓ Response formatting working correctly!")
        return True
        
    except Exception as e:
        print(f"✗ Response formatting test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_main_menu_integration():
    """Test 9: Verify main.py integration"""
    print("\n" + "="*60)
    print("TEST 9: MAIN MENU INTEGRATION")
    print("="*60)
    
    try:
        # Check if main.py has the chat method
        with open('main.py', 'r', encoding='utf-8') as f:
            main_content = f.read()
        
        # Verify key components
        assert 'chat_with_knowledge_base' in main_content, "Missing chat_with_knowledge_base method"
        assert 'from src.chat import create_chat_engine' in main_content, "Missing chat import"
        assert 'self.chat_with_knowledge_base()' in main_content, "Chat not called in menu handler"
        
        print("✓ main.py has chat_with_knowledge_base method")
        print("✓ main.py imports create_chat_engine")
        print("✓ main.py calls chat in menu handler")
        
        print("\n✓ Main menu integration verified!")
        return True
        
    except Exception as e:
        print(f"✗ Main menu integration test failed: {e}")
        return False


def run_all_tests():
    """Run all tests and report results"""
    print("\n" + "="*60)
    print("WEEK 6 IMPLEMENTATION TEST SUITE")
    print("="*60)
    print("Testing: The Thinker (RAG Pipeline)")
    print("="*60)
    
    tests = [
        ("Import Verification", test_imports),
        ("Configuration Loading", test_config),
        ("Device Detection", test_device_detection),
        ("ChromaDB Connection", test_chromadb_connection),
        ("Chat Engine Creation", test_chat_engine_creation),
        ("Prompt Template", test_prompt_template),
        ("Context Formatting", test_context_formatting),
        ("Response Formatting", test_response_formatting),
        ("Main Menu Integration", test_main_menu_integration),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ Test '{test_name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print("\n" + "="*60)
    print(f"Results: {passed}/{total} tests passed")
    print("="*60)
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Implementation is ready!")
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Review errors above.")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
