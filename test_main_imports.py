"""
Test that main.py can be imported without errors.
This verifies all imports in main.py work correctly.
"""

import sys
import os

print("=" * 70)
print("TESTING MAIN.PY IMPORTS")
print("=" * 70)

print("\n[TEST] Attempting to import main.py module...")
try:
    # Import main module (this will execute all imports in main.py)
    import main
    print("✓ PASS: main.py imports successfully")
    print("✓ All dependencies resolved correctly")
    
    # Check that main components exist
    if hasattr(main, 'ALPApplication'):
        print("✓ PASS: ALPApplication class found")
    if hasattr(main, 'main'):
        print("✓ PASS: main() function found")
    
except ImportError as e:
    print(f"✗ FAIL: Import error in main.py - {e}")
    sys.exit(1)
except Exception as e:
    print(f"✗ FAIL: Error importing main.py - {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("MAIN.PY IMPORT TEST COMPLETE")
print("=" * 70)
print("\n✓ main.py structure is valid")
print("✓ All imports work correctly")
print("✓ No ModuleNotFoundError detected")

