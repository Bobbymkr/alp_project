"""
Week -6 Installation Verification
Verifies all critical libraries are installed correctly.
"""

print("=" * 70)
print("WEEK -6 INSTALLATION VERIFICATION")
print("=" * 70)

errors = []
success_count = 0

# Test 1: ChromaDB
try:
    print("  Testing chromadb...")
    import chromadb
    print("✓ PASS: chromadb imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: chromadb import failed: {e}")
    errors.append("chromadb")
except Exception as e:
    print(f"✗ FAIL: chromadb import error: {e}")
    errors.append("chromadb")

# Test 2: LangChain
try:
    print("  Testing langchain...")
    import langchain
    print("✓ PASS: langchain imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: langchain import failed: {e}")
    errors.append("langchain")
except Exception as e:
    print(f"✗ FAIL: langchain import error: {e}")
    errors.append("langchain")

# Test 3: PyTorch
try:
    print("  Attempting to import torch (this may take 10-30 seconds)...")
    import sys
    import time
    start_time = time.time()
    import torch
    elapsed = time.time() - start_time
    print(f"✓ PASS: torch imported successfully (took {elapsed:.1f} seconds)")
    try:
        print("  Checking CUDA availability...")
        cuda_available = torch.cuda.is_available()
        print(f"  CUDA available: {cuda_available}")
        if cuda_available:
            print(f"  CUDA device count: {torch.cuda.device_count()}")
        else:
            print("  Note: Running on CPU (this is fine - PyTorch works on CPU)")
    except Exception as cuda_error:
        print(f"  Warning: Could not check CUDA availability: {cuda_error}")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: torch import failed: {e}")
    errors.append("torch")
except Exception as e:
    print(f"✗ FAIL: torch import error: {e}")
    errors.append("torch")

# Test 4: PyMuPDF
try:
    print("  Testing pymupdf...")
    import pymupdf
    print("✓ PASS: pymupdf imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: pymupdf import failed: {e}")
    errors.append("pymupdf")
except Exception as e:
    print(f"✗ FAIL: pymupdf import error: {e}")
    errors.append("pymupdf")

# Test 5: PyYAML
try:
    print("  Testing yaml...")
    import yaml
    print("✓ PASS: yaml (PyYAML) imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: yaml import failed: {e}")
    errors.append("yaml")
except Exception as e:
    print(f"✗ FAIL: yaml import error: {e}")
    errors.append("yaml")

# Test 6: bcrypt
try:
    print("  Testing bcrypt...")
    import bcrypt
    print("✓ PASS: bcrypt imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: bcrypt import failed: {e}")
    errors.append("bcrypt")
except Exception as e:
    print(f"✗ FAIL: bcrypt import error: {e}")
    errors.append("bcrypt")

# Test 7: cryptography
try:
    print("  Testing cryptography...")
    import cryptography
    print("✓ PASS: cryptography imported successfully")
    success_count += 1
except ImportError as e:
    print(f"✗ FAIL: cryptography import failed: {e}")
    errors.append("cryptography")
except Exception as e:
    print(f"✗ FAIL: cryptography import error: {e}")
    errors.append("cryptography")

# Summary
print("\n" + "=" * 70)
print("VERIFICATION SUMMARY")
print("=" * 70)
print(f"✓ Passed: {success_count}/7")
if errors:
    print(f"✗ Failed: {len(errors)}")
    print(f"  Failed libraries: {', '.join(errors)}")
    print("\n[ERROR] Some libraries failed to import!")
    exit(1)
else:
    print("✗ Failed: 0")
    print("\n[SUCCESS] All critical libraries installed correctly!")
    print("=" * 70)

