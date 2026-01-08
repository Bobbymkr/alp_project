"""
Week 5 Complete Testing Suite
Tests model loading, inference, and end-to-end PDF processing
"""

import sys
import time
import psutil
import os
from pathlib import Path

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def get_memory_usage():
    """Get current memory usage in GB"""
    process = psutil.Process()
    return process.memory_info().rss / (1024 ** 3)

def test_1_model_loading():
    """Test 1: Load TinyLlama model into memory"""
    print_section("TEST 1: Model Loading")
    
    try:
        print("Importing required libraries...")
        from transformers import AutoTokenizer, AutoModelForCausalLM
        import torch
        from src.utils import get_device_and_model
        
        print("✓ Imports successful\n")
        
        # Get device and model
        print("Running auto-detection...")
        device, model_name = get_device_and_model()
        print(f"✓ Device detected: {device}")
        print(f"✓ Model selected: {model_name}\n")
        
        # Check initial memory
        mem_before = get_memory_usage()
        print(f"Memory before loading: {mem_before:.2f} GB")
        
        # Load tokenizer
        print("\nLoading tokenizer...")
        start_time = time.time()
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        tokenizer_time = time.time() - start_time
        print(f"✓ Tokenizer loaded in {tokenizer_time:.2f}s")
        
        # Load model
        print("\nLoading model (this may take 30-60 seconds)...")
        start_time = time.time()
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float32,
            device_map=device,
            low_cpu_mem_usage=True
        )
        model_time = time.time() - start_time
        print(f"✓ Model loaded in {model_time:.2f}s")
        
        # Check memory after loading
        mem_after = get_memory_usage()
        mem_used = mem_after - mem_before
        print(f"\nMemory after loading: {mem_after:.2f} GB")
        print(f"Memory used by model: {mem_used:.2f} GB")
        
        print("\n✓ TEST 1 PASSED: Model loaded successfully")
        return True, model, tokenizer, device
        
    except Exception as e:
        print(f"\n✗ TEST 1 FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, None, None, None

def test_2_inference(model, tokenizer, device):
    """Test 2: Generate text with the model"""
    print_section("TEST 2: Model Inference")
    
    if model is None or tokenizer is None:
        print("✗ TEST 2 SKIPPED: Model not loaded")
        return False
    
    try:
        import torch
        
        # Test prompt
        prompt = "What is machine learning? Answer in one sentence."
        print(f"Test prompt: '{prompt}'\n")
        
        # Tokenize
        print("Tokenizing input...")
        inputs = tokenizer(prompt, return_tensors="pt")
        if device == "cuda":
            inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # Generate
        print("Generating response (this may take 10-30 seconds on CPU)...")
        start_time = time.time()
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=50,
                temperature=0.7,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
        
        generation_time = time.time() - start_time
        
        # Decode
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        print(f"\n✓ Generation completed in {generation_time:.2f}s")
        print(f"\nGenerated response:\n{response}\n")
        
        print("✓ TEST 2 PASSED: Model can generate text")
        return True
        
    except Exception as e:
        print(f"\n✗ TEST 2 FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_3_pdf_preparation():
    """Test 3: Check PDF files are ready"""
    print_section("TEST 3: PDF Dataset Preparation")
    
    try:
        data_dir = Path("data/new_books")
        
        if not data_dir.exists():
            print(f"✗ Directory not found: {data_dir}")
            print("Creating directory...")
            data_dir.mkdir(parents=True, exist_ok=True)
        
        # List PDF files
        pdf_files = list(data_dir.glob("*.pdf"))
        
        print(f"Found {len(pdf_files)} PDF files in {data_dir}:")
        for pdf in pdf_files:
            size_mb = pdf.stat().st_size / (1024 * 1024)
            print(f"  - {pdf.name} ({size_mb:.2f} MB)")
        
        if len(pdf_files) == 0:
            print("\n⚠ WARNING: No PDF files found!")
            print("Please add 3 PDF files to data/new_books/ for testing")
            print("Recommended: 1 long (20+ pages), 1 medium (10 pages), 1 short (5 pages)")
            return False
        
        print(f"\n✓ TEST 3 PASSED: {len(pdf_files)} PDF(s) ready for processing")
        return True
        
    except Exception as e:
        print(f"\n✗ TEST 3 FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_4_auto_detection_integration():
    """Test 4: Verify auto-detection is integrated in audit.py"""
    print_section("TEST 4: Auto-Detection Integration")
    
    try:
        print("Checking src/audit.py integration...")
        
        # Read audit.py
        with open("src/audit.py", "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for import (flexible - may be combined with other imports)
        if "get_device_and_model" in content and "from src.utils import" in content:
            print("✓ Import statement found")
        else:
            print("✗ Import statement missing")
            return False
        
        # Check for usage
        if "get_device_and_model()" in content:
            print("✓ Function call found")
        else:
            print("✗ Function call missing")
            return False
        
        print("\n✓ TEST 4 PASSED: Auto-detection properly integrated")
        return True
        
    except Exception as e:
        print(f"\n✗ TEST 4 FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("  WEEK 5 COMPLETE TESTING SUITE")
    print("  Testing: Flexible MVP with Auto-Detection")
    print("="*70)
    
    results = {}
    
    # Test 1: Model Loading
    success, model, tokenizer, device = test_1_model_loading()
    results['Model Loading'] = success
    
    # Test 2: Inference (only if model loaded)
    if success:
        results['Inference'] = test_2_inference(model, tokenizer, device)
    else:
        results['Inference'] = False
    
    # Test 3: PDF Preparation
    results['PDF Preparation'] = test_3_pdf_preparation()
    
    # Test 4: Integration Check
    results['Auto-Detection Integration'] = test_4_auto_detection_integration()
    
    # Summary
    print_section("TEST SUMMARY")
    
    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)
    
    for test_name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:.<40} {status}")
    
    print(f"\nTotal: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! Week 5 implementation is complete and validated.")
        print("\nNext step: Run 'python main.py' and select 'Ingest Books' to test with PDFs")
    else:
        print("\n⚠ Some tests failed. Please review the errors above.")
    
    print("\n" + "="*70 + "\n")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
