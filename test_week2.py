"""
Week 2 Test Suite - Security Hardening
Tests for enhanced security features added in Week 2
Version: 1.0
"""

import os
import sys
import time
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from utils import load_config, setup_logging
from security import SecurityManager


def test_password_strength_validation():
    """
    Test Week 2: Password strength validation.
    """
    print("\n" + "=" * 80)
    print("TEST 1: Password Strength Validation")
    print("=" * 80)
    
    config = load_config()
    security_manager = SecurityManager(config)
    
    test_cases = [
        ("short", False, "Too short"),
        ("alllowercase", False, "No uppercase"),
        ("ALLUPPERCASE", False, "No lowercase"),
        ("NoDigitsHere", False, "No digits"),
        ("ValidPass123", True, "Valid password"),
        ("AnotherGood1", True, "Another valid"),
    ]
    
    passed = 0
    failed = 0
    
    for password, should_pass, description in test_cases:
        is_valid, errors = security_manager.validate_password_strength(password)
        
        if is_valid == should_pass:
            print(f"   ✓ PASS: {description} - '{password}'")
            passed += 1
        else:
            print(f"   ✗ FAIL: {description} - '{password}'")
            if errors:
                for error in errors:
                    print(f"      Error: {error}")
            failed += 1
    
    print(f"\n   Results: {passed} passed, {failed} failed")
    return failed == 0


def test_rate_limiting():
    """
    Test Week 2: Rate limiting and lockout mechanism.
    """
    print("\n" + "=" * 80)
    print("TEST 2: Rate Limiting & Lockout")
    print("=" * 80)
    
    # Create temporary config with lower lockout settings for testing
    config = load_config()
    config['security']['max_login_attempts'] = 3
    config['security']['lockout_duration_seconds'] = 5  # 5 seconds for testing
    config['security']['password_hash_file'] = 'data/.test_password_hash_ratelimit'
    
    security_manager = SecurityManager(config)
    
    # Set a test password
    test_password = "TestPass123"
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    security_manager.set_master_password(test_password)
    
    print("   Testing failed login attempts...")
    
    # Attempt 1-3: Should fail but not lock
    for i in range(1, 4):
        result = security_manager.authenticate("WrongPassword")
        if not result:
            print(f"   ✓ Attempt {i}: Failed as expected")
        else:
            print(f"   ✗ Attempt {i}: Should have failed")
            return False
    
    # Attempt 4: Should be locked out
    if security_manager.is_locked_out():
        print("   ✓ System locked after max attempts")
    else:
        print("   ✗ System should be locked out")
        return False
    
    # Try to authenticate while locked (should fail even with correct password)
    result = security_manager.authenticate(test_password)
    if not result:
        print("   ✓ Authentication blocked while locked out")
    else:
        print("   ✗ Should not authenticate while locked")
        return False
    
    # Wait for lockout to expire
    print("   Waiting for lockout to expire (5 seconds)...")
    time.sleep(6)
    
    # Should be able to authenticate now
    result = security_manager.authenticate(test_password)
    if result:
        print("   ✓ Authentication successful after lockout expired")
    else:
        print("   ✗ Should authenticate after lockout expired")
        return False
    
    # Cleanup
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    return True


def test_file_permissions():
    """
    Test Week 2: File permission validation.
    """
    print("\n" + "=" * 80)
    print("TEST 3: File Permission Validation")
    print("=" * 80)
    
    config = load_config()
    config['security']['password_hash_file'] = 'data/.test_password_hash_perms'
    
    security_manager = SecurityManager(config)
    
    # Create a test password file
    test_password = "TestPass123"
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    security_manager.set_master_password(test_password)
    
    # Check if file has correct permissions (0o600)
    if security_manager.validate_file_permissions(config['security']['password_hash_file'], 0o600):
        print("   ✓ Password file has correct permissions (0o600)")
        result = True
    else:
        print("   ✗ Password file has incorrect permissions")
        result = False
    
    # Cleanup
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    return result


def test_audit_logging():
    """
    Test Week 2: Audit logging functionality.
    """
    print("\n" + "=" * 80)
    print("TEST 4: Audit Logging")
    print("=" * 80)
    
    config = load_config()
    config['security']['audit_log_file'] = 'logs/test_security_audit.log'
    config['security']['password_hash_file'] = 'data/.test_password_hash_audit'
    
    # Remove old audit log if exists
    if os.path.exists(config['security']['audit_log_file']):
        os.remove(config['security']['audit_log_file'])
    
    security_manager = SecurityManager(config)
    
    # Perform some operations that should be logged
    test_password = "TestPass123"
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    security_manager.set_master_password(test_password)
    security_manager.authenticate(test_password)
    security_manager.authenticate("WrongPassword")
    
    # Check if audit log was created and has entries
    if os.path.exists(config['security']['audit_log_file']):
        with open(config['security']['audit_log_file'], 'r') as f:
            log_content = f.read()
            
        if len(log_content) > 0:
            print("   ✓ Audit log created and populated")
            print(f"   ✓ Log entries found: {len(log_content.splitlines())}")
            result = True
        else:
            print("   ✗ Audit log is empty")
            result = False
    else:
        print("   ✗ Audit log file not created")
        result = False
    
    # Cleanup
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    if os.path.exists(config['security']['audit_log_file']):
        os.remove(config['security']['audit_log_file'])
    
    return result


def test_security_status():
    """
    Test Week 2: Security status reporting.
    """
    print("\n" + "=" * 80)
    print("TEST 5: Security Status Reporting")
    print("=" * 80)
    
    config = load_config()
    config['security']['password_hash_file'] = 'data/.test_password_hash_status'
    
    security_manager = SecurityManager(config)
    
    # Get status before password is set
    status = security_manager.get_security_status()
    
    if not status['password_set']:
        print("   ✓ Correctly reports no password set")
    else:
        print("   ✗ Should report no password set")
        return False
    
    # Set password and check status again
    test_password = "TestPass123"
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    security_manager.set_master_password(test_password)
    
    status = security_manager.get_security_status()
    
    checks_passed = 0
    checks_total = 4
    
    if status['password_set']:
        print("   ✓ Correctly reports password is set")
        checks_passed += 1
    else:
        print("   ✗ Should report password is set")
    
    if status['password_file_exists']:
        print("   ✓ Password file exists")
        checks_passed += 1
    else:
        print("   ✗ Password file should exist")
    
    if status['backup_encryption_enabled']:
        print("   ✓ Backup encryption enabled")
        checks_passed += 1
    else:
        print("   ✗ Backup encryption should be enabled")
    
    if not status['locked_out']:
        print("   ✓ Not locked out")
        checks_passed += 1
    else:
        print("   ✗ Should not be locked out")
    
    print(f"\n   Status checks: {checks_passed}/{checks_total} passed")
    
    # Cleanup
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    return checks_passed == checks_total


def test_enhanced_authentication():
    """
    Test Week 2: Enhanced authentication with audit logging.
    """
    print("\n" + "=" * 80)
    print("TEST 6: Enhanced Authentication")
    print("=" * 80)
    
    config = load_config()
    config['security']['password_hash_file'] = 'data/.test_password_hash_enhanced'
    
    security_manager = SecurityManager(config)
    
    # Set password
    test_password = "TestPass123"
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    if not security_manager.set_master_password(test_password):
        print("   ✗ Failed to set password")
        return False
    
    print("   ✓ Password set successfully")
    
    # Test successful authentication
    if security_manager.authenticate(test_password):
        print("   ✓ Successful authentication with correct password")
    else:
        print("   ✗ Should authenticate with correct password")
        return False
    
    # Test failed authentication
    if not security_manager.authenticate("WrongPassword"):
        print("   ✓ Failed authentication with wrong password")
    else:
        print("   ✗ Should fail with wrong password")
        return False
    
    # Cleanup
    if os.path.exists(config['security']['password_hash_file']):
        os.remove(config['security']['password_hash_file'])
    
    return True


def run_all_tests():
    """
    Run all Week 2 tests.
    """
    print("\n" + "=" * 80)
    print("WEEK 2 TEST SUITE - SECURITY HARDENING")
    print("Autonomous Learning Partner (ALP)")
    print("=" * 80)
    
    tests = [
        ("Password Strength Validation", test_password_strength_validation),
        ("Rate Limiting & Lockout", test_rate_limiting),
        ("File Permission Validation", test_file_permissions),
        ("Audit Logging", test_audit_logging),
        ("Security Status Reporting", test_security_status),
        ("Enhanced Authentication", test_enhanced_authentication),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n   ✗ EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print("\n" + "=" * 80)
    print(f"Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 80)
    
    if passed == total:
        print("\n🎉 ALL WEEK 2 TESTS PASSED!")
        return True
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review.")
        return False


if __name__ == "__main__":
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Fatal error running tests: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

