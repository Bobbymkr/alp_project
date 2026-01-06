"""
Day 7 Security Verification Test
Tests all foundational security functions and vulnerability checks
"""

import os
import sys
from src.security import hash_password, verify_password, derive_key, encrypt_data, decrypt_data


def test_vulnerability_1_plain_text():
    """VULNERABILITY 1: Check that only hash is stored, not plain text"""
    print("\n[VULNERABILITY 1] Testing Plain Text Password Protection...")
    
    test_password = "TestPassword123"
    hashed = hash_password(test_password)
    
    # Check 1: Hash should not contain the password
    if test_password in hashed:
        print("✗ FAIL: Password found in hash!")
        return False
    
    # Check 2: Hash should be long (bcrypt hashes are ~60 characters)
    if len(hashed) < 50:
        print("✗ FAIL: Hash too short!")
        return False
    
    # Check 3: Hash should look like a bcrypt hash (starts with $2b$)
    if not hashed.startswith("$2b$") and not hashed.startswith("$2a$"):
        print(f"✗ FAIL: Hash doesn't look like bcrypt: {hashed[:20]}...")
        return False
    
    print("✓ PASS: Only hash is stored (not plain text)")
    print(f"  Hash format: {hashed[:20]}... (length: {len(hashed)})")
    return True


def test_vulnerability_2_lost_key():
    """VULNERABILITY 2: Verify key derivation is deterministic"""
    print("\n[VULNERABILITY 2] Testing Key Derivation...")
    
    test_password = "TestPassword123"
    key1 = derive_key(test_password)
    key2 = derive_key(test_password)
    
    # Check: Same password should produce same key
    if key1 != key2:
        print("✗ FAIL: Key derivation is not deterministic!")
        return False
    
    # Check: Key should be 64 hex characters (SHA256)
    if len(key1) != 64:
        print(f"✗ FAIL: Key length incorrect: {len(key1)} (expected 64)")
        return False
    
    print("✓ PASS: Key derivation is deterministic")
    print(f"  Key length: {len(key1)} characters (SHA256)")
    print("  ⚠️  REMINDER: Write password in physical notebook (offline)")
    return True


def test_vulnerability_3_hard_coded_paths():
    """VULNERABILITY 3: Check that paths come from config.yaml"""
    print("\n[VULNERABILITY 3] Testing Configuration-Based Paths...")
    
    import yaml
    
    if not os.path.exists("config.yaml"):
        print("✗ FAIL: config.yaml not found!")
        return False
    
    with open("config.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    # Check paths section exists
    if 'paths' not in config:
        print("✗ FAIL: 'paths' section not in config.yaml!")
        return False
    
    paths = config['paths']
    
    # Check Day 7 required paths
    required_paths = ['data_folder', 'chroma_db_path', 'new_books_folder', 'log_file']
    for path_key in required_paths:
        if path_key not in paths:
            print(f"✗ FAIL: '{path_key}' not in config.yaml paths!")
            return False
        
        # Check paths start with ./ (relative)
        path_value = paths[path_key]
        if not path_value.startswith('./'):
            print(f"✗ FAIL: Path '{path_key}' = '{path_value}' doesn't start with './'")
            return False
    
    print("✓ PASS: All paths read from config.yaml")
    print(f"  Paths: {', '.join(required_paths)}")
    return True


def test_vulnerability_4_weak_hash():
    """VULNERABILITY 4: Check that bcrypt is used (not weak hashes)"""
    print("\n[VULNERABILITY 4] Testing Strong Hash Algorithm...")
    
    # Read security.py source to verify bcrypt usage
    security_file = "src/security.py"
    if not os.path.exists(security_file):
        print("✗ FAIL: src/security.py not found!")
        return False
    
    with open(security_file, 'r') as f:
        content = f.read()
    
    # Check: Should use bcrypt
    if 'bcrypt' not in content.lower():
        print("✗ FAIL: bcrypt not found in security.py!")
        return False
    
    # Check: Should NOT use weak hashes
    weak_hashes = ['md5', 'sha1', 'hashlib.md5', 'hashlib.sha1']
    for weak_hash in weak_hashes:
        if weak_hash in content.lower():
            print(f"✗ FAIL: Weak hash '{weak_hash}' found in security.py!")
            return False
    
    # Test actual function uses bcrypt
    test_password = "TestPassword123"
    hashed = hash_password(test_password)
    
    # Bcrypt hashes start with $2a$ or $2b$
    if not (hashed.startswith("$2a$") or hashed.startswith("$2b$")):
        print(f"✗ FAIL: hash_password() doesn't produce bcrypt hash!")
        return False
    
    print("✓ PASS: Using bcrypt (strong hash algorithm)")
    print(f"  Hash type: bcrypt (starts with $2b$)")
    return True


def test_security_functions():
    """Test all Day 7 security functions work correctly"""
    print("\n[FUNCTION TESTS] Testing Security Functions...")
    
    test_password = "TestPassword123"
    
    # Test 1: hash_password
    try:
        hashed = hash_password(test_password)
        if not hashed or len(hashed) < 50:
            print("✗ FAIL: hash_password() returned invalid hash")
            return False
        print("✓ hash_password() works")
    except Exception as e:
        print(f"✗ FAIL: hash_password() error: {e}")
        return False
    
    # Test 2: verify_password
    try:
        if not verify_password(test_password, hashed):
            print("✗ FAIL: verify_password() failed for correct password")
            return False
        if verify_password("WrongPassword", hashed):
            print("✗ FAIL: verify_password() accepted wrong password")
            return False
        print("✓ verify_password() works")
    except Exception as e:
        print(f"✗ FAIL: verify_password() error: {e}")
        return False
    
    # Test 3: derive_key
    try:
        key = derive_key(test_password)
        if len(key) != 64:
            print(f"✗ FAIL: derive_key() returned invalid key (length: {len(key)})")
            return False
        print("✓ derive_key() works")
    except Exception as e:
        print(f"✗ FAIL: derive_key() error: {e}")
        return False
    
    # Test 4: encrypt_data and decrypt_data
    try:
        test_data = b"This is secret test data"
        encrypted = encrypt_data(test_data, key)
        if encrypted == test_data:
            print("✗ FAIL: encrypt_data() didn't encrypt data")
            return False
        decrypted = decrypt_data(encrypted, key)
        if decrypted != test_data:
            print("✗ FAIL: decrypt_data() didn't decrypt correctly")
            return False
        print("✓ encrypt_data() and decrypt_data() work")
    except Exception as e:
        print(f"✗ FAIL: Encryption/decryption error: {e}")
        return False
    
    return True


def main():
    """Run all Day 7 verification tests"""
    print("=" * 70)
    print("DAY 7 SECURITY VERIFICATION")
    print("=" * 70)
    
    all_passed = True
    
    # Test security functions
    if not test_security_functions():
        all_passed = False
    
    # Test vulnerabilities
    if not test_vulnerability_1_plain_text():
        all_passed = False
    
    if not test_vulnerability_2_lost_key():
        all_passed = False
    
    if not test_vulnerability_3_hard_coded_paths():
        all_passed = False
    
    if not test_vulnerability_4_weak_hash():
        all_passed = False
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    if all_passed:
        print("✓ ALL TESTS PASSED")
        print("✓ ALL VULNERABILITY CHECKS PASSED")
        print("\n✓ Day 7 Security Shield is ACTIVE")
        return 0
    else:
        print("✗ SOME TESTS FAILED")
        print("✗ Please review failures above")
        return 1


if __name__ == "__main__":
    sys.exit(main())

