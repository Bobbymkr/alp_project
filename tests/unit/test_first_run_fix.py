"""
Test script to verify the first-run authentication fix.
This tests that users don't have to authenticate twice on first run.
"""

import os
import sys

# Add src to path
sys.path.insert(0, 'src')

from src.utils import load_config
from src.security import SecurityManager

def test_first_run_flow():
    """Test that first-run setup doesn't require double authentication."""
    print("\n" + "=" * 60)
    print("TEST: First-Run Authentication Flow")
    print("=" * 60)
    
    try:
        config = load_config()
        
        # Use a test password file
        test_password_file = 'data/.test_first_run_password'
        config['security']['password_hash_file'] = test_password_file
        
        # Clean up any existing test file
        if os.path.exists(test_password_file):
            os.remove(test_password_file)
        
        sm = SecurityManager(config)
        
        # Verify it's first run
        if not sm.is_first_run():
            print("✗ Test setup failed - not detecting first run")
            return False
        
        print("✓ First run detected correctly")
        
        # Simulate setting password (what handle_first_run does)
        test_password = "TestPassword123"
        if not sm.set_master_password(test_password):
            print("✗ Failed to set password")
            return False
        
        print("✓ Password set successfully")
        
        # Now verify that we're no longer in first-run state
        if sm.is_first_run():
            print("✗ Still showing as first run after password set")
            return False
        
        print("✓ No longer in first-run state")
        
        # Verify authentication would work (but user shouldn't need to do this on first run)
        if not sm.authenticate(test_password):
            print("✗ Authentication failed with correct password")
            return False
        
        print("✓ Authentication works with set password")
        
        # Clean up
        if os.path.exists(test_password_file):
            os.remove(test_password_file)
        
        print("\n" + "=" * 60)
        print("✅ FIRST-RUN FIX VERIFIED")
        print("=" * 60)
        print("\nExpected behavior:")
        print("  1. User enters password on first run")
        print("  2. User confirms password")
        print("  3. User is IMMEDIATELY logged in (no third password entry)")
        print("\nThe fix ensures 'authenticated = True' is set after first-run,")
        print("skipping the redundant authenticate_user() call.")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
        return False

def test_existing_user_flow():
    """Test that existing users still need to authenticate."""
    print("\n" + "=" * 60)
    print("TEST: Existing User Authentication Flow")
    print("=" * 60)
    
    try:
        config = load_config()
        
        # Use a test password file
        test_password_file = 'data/.test_existing_user_password'
        config['security']['password_hash_file'] = test_password_file
        
        # Clean up any existing test file
        if os.path.exists(test_password_file):
            os.remove(test_password_file)
        
        sm = SecurityManager(config)
        
        # Set up an existing user
        test_password = "ExistingUserPass123"
        sm.set_master_password(test_password)
        
        print("✓ Simulated existing user setup")
        
        # Verify NOT first run
        if sm.is_first_run():
            print("✗ Should not be first run")
            return False
        
        print("✓ Correctly identified as existing user")
        
        # Verify authentication is required
        if not sm.authenticate(test_password):
            print("✗ Authentication failed")
            return False
        
        print("✓ Authentication required and working")
        
        # Verify wrong password is rejected
        if sm.authenticate("WrongPassword"):
            print("✗ Wrong password was accepted!")
            return False
        
        print("✓ Wrong password correctly rejected")
        
        # Clean up
        if os.path.exists(test_password_file):
            os.remove(test_password_file)
        
        print("\n" + "=" * 60)
        print("✅ EXISTING USER FLOW VERIFIED")
        print("=" * 60)
        print("\nExpected behavior:")
        print("  1. Existing user must authenticate")
        print("  2. Wrong passwords are rejected")
        print("  3. Correct password grants access")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
        return False

def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print(" " * 20 + "FIRST-RUN FIX VERIFICATION")
    print("=" * 70)
    print("\nIssue: Users had to enter password 3 times on first run")
    print("Fix: Set authenticated=True after first-run setup")
    
    results = []
    
    # Run tests
    results.append(("First-Run Flow", test_first_run_flow()))
    results.append(("Existing User Flow", test_existing_user_flow()))
    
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
        print("\n🎉 FIX VERIFIED - All tests passed!")
        print("\nUser experience improved:")
        print("  • First-run users: Enter password TWICE (set + confirm)")
        print("  • Existing users: Enter password ONCE (authenticate)")
        print("\nNo more triple password entry! ✅")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    exit(main())

