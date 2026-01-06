"""
Week -6 Quick Installation Verification (without torch)
Verifies all critical libraries except torch first.
"""

print("=" * 70)
print("WEEK -6 QUICK VERIFICATION (Testing fast libraries first)")
print("=" * 70)

errors = []
success_count = 0

# Test 1: ChromaDB
try:
    print("  Testing chromadb...")
    import chromadb
    print("✓ PASS: chromadb imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: chromadb import failed: {e}")
    errors.append("chromadb")

# Test 2: LangChain
try:
    print("  Testing langchain...")
    import langchain
    print("✓ PASS: langchain imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: langchain import failed: {e}")
    errors.append("langchain")

# Test 3: PyMuPDF
try:
    print("  Testing pymupdf...")
    import pymupdf
    print("✓ PASS: pymupdf imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: pymupdf import failed: {e}")
    errors.append("pymupdf")

# Test 4: PyYAML
try:
    print("  Testing yaml...")
    import yaml
    print("✓ PASS: yaml (PyYAML) imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: yaml import failed: {e}")
    errors.append("yaml")

# Test 5: bcrypt
try:
    print("  Testing bcrypt...")
    import bcrypt
    print("✓ PASS: bcrypt imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: bcrypt import failed: {e}")
    errors.append("bcrypt")

# Test 6: cryptography
try:
    print("  Testing cryptography...")
    import cryptography
    print("✓ PASS: cryptography imported successfully")
    success_count += 1
except Exception as e:
    print(f"✗ FAIL: cryptography import failed: {e}")
    errors.append("cryptography")

# Summary (without torch)
print("\n" + "=" * 70)
print("QUICK VERIFICATION SUMMARY (6/7 libraries)")
print("=" * 70)
print(f"✓ Passed: {success_count}/6")
if errors:
    print(f"✗ Failed: {len(errors)}")
    print(f"  Failed libraries: {', '.join(errors)}")
    print("\n[ERROR] Some libraries failed to import!")
else:
    print("✗ Failed: 0")
    print("\n[SUCCESS] All fast libraries installed correctly!")
    print("\nNote: torch test skipped (it's slow).")
    print("  To test torch separately, run: python -c 'import torch; print(\"torch OK\")'")
    print("=" * 70)

