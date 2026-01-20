#!/usr/bin/env python3
"""
Test Chat with Ingested Documents
"""

import sys
import os

# Add src to path
sys.path.insert(0, "src")


def test_chat_functionality():
    """Test chat functionality with ingested documents."""
    print("=" * 60)
    print("CHAT FUNCTIONALITY TEST")
    print("=" * 60)

    try:
        # Initialize components
        from src.utils import load_config, setup_logging_advanced
        from src.chat import ChatEngine

        config = load_config()
        logger = setup_logging_advanced(config)

        print("[PASS] Configuration loaded")

        # Check database status
        import chromadb
        from chromadb.config import Settings

        chroma_config = config.get("chromadb", {})
        persist_dir = chroma_config.get("persist_directory", "data/chroma_db")

        client = chromadb.PersistentClient(
            path=persist_dir,
            settings=chromadb.config.Settings(
                anonymized_telemetry=False, allow_reset=True
            ),
        )
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        collection = client.get_collection(name=collection_name)
        count = collection.count()

        print(f"[PASS] Database: {count} documents available")

        if count == 0:
            print("[WARN] No documents found - cannot test chat")
            return False

        # Initialize chat engine
        chat_engine = ChatEngine(config, logger)
        print("[PASS] Chat engine initialized")

        # Test question
        test_questions = [
            "What is this document about?",
            "What are the main topics discussed?",
            "Summarize the key points",
        ]

        print("\nTesting chat functionality...")

        for i, question in enumerate(test_questions[:1], 1):  # Test first question only
            print(f"\n[Test {i}] Question: {question}")

            # Retrieve context
            chunks = chat_engine.retrieve_context(question)
            print(f"[INFO] Retrieved {len(chunks)} chunks")

            if chunks:
                # Build prompt and generate answer
                context = chat_engine.format_context(chunks)
                prompt = chat_engine.build_prompt(question, context)

                print("[INFO] Generating answer...")
                answer = chat_engine.generate_answer(prompt)

                print(f"[SUCCESS] Answer generated: {answer[:100]}...")
                print(f"[INFO] Answer length: {len(answer)} characters")

                return True
            else:
                print("[FAIL] No relevant context found")
                return False

    except Exception as e:
        print(f"[FAIL] Chat test failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_chat_functionality()
    sys.exit(0 if success else 1)
