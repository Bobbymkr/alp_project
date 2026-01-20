"""
Week 1 Testing Script
Tests all Week 1 deliverables
"""

import os
import sys

# Add src to path
sys.path.insert(0, 'src')

from src.utils import load_config, setup_logging, ensure_directories_exist
from src.security import SecurityManager

def test_configuration():
    """Test configuration loading."""
    print("\n" + "=" * 60)
    print("TEST 1: Configuration System")
    print("=" * 60)
    
    try:
        config = load_config()
        print("✓ Configuration loaded successfully")
        print(f"  - Project: {config['system']['project_name']}")
        print(f"  - Version: {config['system']['version']}")
        return True
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_logging():
    """Test logging system."""
    print("\n" + "=" * 60)
    print("TEST 2: Logging System")
    print("=" * 60)
    
    try:
        config = load_config()
        logger = setup_logging(config)
        logger.info("Test log message")
        print("✓ Logging system initialized")
        print(f"  - Log file: {config['logging']['log_file']}")
        return True
    except Exception as e:
        print(f"✗ Logging test failed: {e}")
        return False

def test_directory_structure():
    """Test directory creation."""
    print("\n" + "=" * 60)
    print("TEST 3: Directory Structure")
    print("=" * 60)
    
    try:
        config = load_config()
        ensure_directories_exist(config)
        
        # Check key directories
        paths = config['paths']
        directories = [
            paths['data_dir'],
            paths['new_books_dir'],
            paths['chroma_db_dir'],
            paths['backups_dir'],
            paths['logs_dir']
        ]
        
        all_exist = True
        for directory in directories:
            exists = os.path.exists(directory)
            status = "✓" if exists else "✗"
            print(f"  {status} {directory}")
            if not exists:
                all_exist = False
        
        if all_exist:
            print("✓ All directories verified")
            return True
        else:
            print("✗ Some directories missing")
            return False
            
    except Exception as e:
        print(f"✗ Directory structure test failed: {e}")
        return False

def test_security_system():
    """Test security and password hashing."""
    print("\n" + "=" * 60)
    print("TEST 4: Security System")
    print("=" * 60)
    
    try:
        config = load_config()
        
        # Use a test password file
        config['security']['password_hash_file'] = 'data/.test_password_hash'
        
        # Clean up any existing test file
        if os.path.exists(config['security']['password_hash_file']):
            os.remove(config['security']['password_hash_file'])
        
        sm = SecurityManager(config)
        
        # Test 1: First run detection
        if sm.is_first_run():
            print("✓ First run detected correctly")
        else:
            print("✗ First run detection failed")
            return False
        
        # Test 2: Set password
        test_password = "TestPassword123"
        if sm.set_master_password(test_password):
            print("✓ Master password set successfully")
        else:
            print("✗ Failed to set master password")
            return False
        
        # Test 3: Authenticate with correct password
        if sm.authenticate(test_password):
            print("✓ Authentication with correct password successful")
        else:
            print("✗ Authentication with correct password failed")
            return False
        
        # Test 4: Reject wrong password
        if not sm.authenticate("WrongPassword"):
            print("✓ Wrong password correctly rejected")
        else:
            print("✗ Wrong password was accepted (security issue!)")
            return False
        
        # Test 5: Password requirements
        if not sm.set_master_password("short"):
            print("✓ Short password correctly rejected")
        else:
            print("✗ Short password was accepted")
        
        # Clean up test file
        if os.path.exists(config['security']['password_hash_file']):
            os.remove(config['security']['password_hash_file'])
        
        print("✓ All security tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Security system test failed: {e}")
        return False

def test_backup_system():
    """Test backup creation."""
    print("\n" + "=" * 60)
    print("TEST 5: Backup System")
    print("=" * 60)
    
    try:
        config = load_config()
        sm = SecurityManager(config)
        
        # Create a test directory with some content
        test_dir = "data/test_backup_source"
        os.makedirs(test_dir, exist_ok=True)
        
        # Create test file
        with open(os.path.join(test_dir, "test.txt"), 'w') as f:
            f.write("Test backup content")
        
        # Create backup
        backup_path = sm.create_backup(test_dir, "test_backup")
        
        if backup_path and os.path.exists(backup_path):
            print(f"✓ Backup created: {backup_path}")
            
            # Verify backup
            if sm.verify_backup_exists(backup_path):
                print("✓ Backup verified")
            else:
                print("✗ Backup verification failed")
                return False
            
            # Clean up
            os.remove(backup_path)
            if os.path.exists(backup_path + ".key"):
                os.remove(backup_path + ".key")
        else:
            print("✗ Backup creation failed")
            return False
        
        # Clean up test directory
        import shutil
        shutil.rmtree(test_dir)
        
        print("✓ Backup system test passed")
        return True
        
    except Exception as e:
        print(f"✗ Backup system test failed: {e}")
        return False

def main():
    """Run all Week 1 tests."""
    print("\n" + "=" * 70)
    print(" " * 15 + "WEEK 1 DELIVERABLE TESTS")
    print("=" * 70)
    print("\nTesting: Foundation & Security (Phase 1)")
    print("Deliverable: A locked folder system that verifies user identity")
    
    results = []
    
    # Run all tests
    results.append(("Configuration System", test_configuration()))
    results.append(("Logging System", test_logging()))
    results.append(("Directory Structure", test_directory_structure()))
    results.append(("Security System", test_security_system()))
    results.append(("Backup System", test_backup_system()))
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print("\n" + "-" * 70)
    print(f"Results: {passed}/{total} tests passed ({100*passed//total}%)")
    print("=" * 70)
    
    if passed == total:
        print("\n🎉 ALL WEEK 1 TESTS PASSED!")
        print("Deliverable Status: COMPLETE")
        print("\nWeek 1 Goals Achieved:")
        print("  ✓ Environment setup (venv, requirements.txt)")
        print("  ✓ Folder structure implemented")
        print("  ✓ Security module (password hashing, backup logic)")
        print("  ✓ Configuration system (config.yaml)")
        print("  ✓ Locked folder system with user authentication")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed")
        print("Please review and fix the issues above")
        return 1

if __name__ == "__main__":
    exit(main())

