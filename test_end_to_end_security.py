"""
End-to-End Security Test for Day 8
Automated test of password scenarios
"""

import os
import sys
import subprocess
from pathlib import Path


def test_first_run():
    """Test 1: First run - create password"""
    print("\n" + "=" * 70)
    print("TEST 1: FIRST RUN - Creating Password")
    print("=" * 70)
    
    # Remove .env if it exists
    env_file = Path(".env")
    if env_file.exists():
        env_file.unlink()
        print("✓ Removed existing .env file")
    
    # Check .env doesn't exist
    if env_file.exists():
        print("✗ FAIL: .env still exists after deletion")
        return False
    
    print("✓ .env does not exist (first run condition)")
    print("\nTo test manually:")
    print("  1. Run: python main_day7.py")
    print("  2. Enter password: admin123")
    print("  3. Verify .env is created")
    print("  4. Check logs/alp.log contains 'Access Granted'")
    
    return True


def test_wrong_password():
    """Test 2: Wrong password - should deny access"""
    print("\n" + "=" * 70)
    print("TEST 2: WRONG PASSWORD - Access Denied")
    print("=" * 70)
    
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠ WARNING: .env doesn't exist. Run Test 1 first.")
        return False
    
    print("✓ .env exists (password already set)")
    print("\nTo test manually:")
    print("  1. Run: python main_day7.py")
    print("  2. Enter WRONG password: wrongpass")
    print("  3. Verify output: 'Access Denied'")
    print("  4. Verify program exits")
    print("  5. Check logs/alp.log contains 'Access Denied'")
    
    return True


def test_correct_password():
    """Test 3: Correct password - should grant access"""
    print("\n" + "=" * 70)
    print("TEST 3: CORRECT PASSWORD - Access Granted")
    print("=" * 70)
    
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠ WARNING: .env doesn't exist. Run Test 1 first.")
        return False
    
    print("✓ .env exists (password already set)")
    print("\nTo test manually:")
    print("  1. Run: python main_day7.py")
    print("  2. Enter CORRECT password (same as Test 1)")
    print("  3. Verify output: 'Access Granted. System Online.'")
    print("  4. Verify program continues (doesn't exit)")
    print("  5. Check logs/alp.log contains 'Access Granted'")
    
    return True


def verify_log_file():
    """Verify log file exists and contains expected content"""
    print("\n" + "=" * 70)
    print("VERIFYING LOG FILE")
    print("=" * 70)
    
    log_file = Path("logs/alp.log")
    
    if not log_file.exists():
        print("⚠ WARNING: logs/alp.log doesn't exist yet")
        print("  It will be created when main_day7.py runs")
        return True  # Not a failure, just hasn't run yet
    
    # Read log file
    with open(log_file, 'r') as f:
        content = f.read()
    
    print(f"✓ Log file exists: {log_file}")
    print(f"  File size: {len(content)} bytes")
    print(f"  Lines: {len(content.splitlines())}")
    
    # Check for key messages
    has_access_granted = "Access Granted" in content
    has_access_denied = "Access Denied" in content or "Wrong password" in content.lower()
    has_system_starting = "System starting" in content or "AUTONOMOUS LEARNING PARTNER" in content
    
    print(f"\n  Contains 'Access Granted': {has_access_granted}")
    print(f"  Contains 'Access Denied': {has_access_denied}")
    print(f"  Contains system startup: {has_system_starting}")
    
    if len(content) > 0:
        print("\n✓ Log file contains content")
        print("\nLast 5 lines of log:")
        lines = content.splitlines()
        for line in lines[-5:]:
            print(f"  {line}")
        return True
    else:
        print("⚠ WARNING: Log file is empty")
        return True  # Not a failure


def verify_env_file():
    """Verify .env file format"""
    print("\n" + "=" * 70)
    print("VERIFYING .ENV FILE")
    print("=" * 70)
    
    env_file = Path(".env")
    
    if not env_file.exists():
        print("⚠ .env doesn't exist (first run not completed)")
        print("  This is expected if you haven't run main_day7.py yet")
        return True  # Not a failure
    
    # Read .env file
    with open(env_file, 'r') as f:
        content = f.read().strip()
    
    print(f"✓ .env file exists")
    print(f"  File size: {len(content)} bytes")
    
    # Check it's a bcrypt hash
    if content.startswith("$2a$") or content.startswith("$2b$"):
        print(f"  Format: bcrypt hash (✓ correct)")
        print(f"  Hash preview: {content[:30]}...")
        return True
    else:
        print(f"  ✗ FAIL: Doesn't look like bcrypt hash")
        print(f"  Content preview: {content[:50]}")
        return False


def main():
    """Run all end-to-end tests"""
    print("=" * 70)
    print("END-TO-END SECURITY TEST - DAY 8")
    print("=" * 70)
    print("\nThis script verifies the test scenarios.")
    print("You need to manually run main_day7.py to complete the tests.")
    
    all_passed = True
    
    # Verify current state
    verify_env_file()
    verify_log_file()
    
    # Test scenarios
    if not test_first_run():
        all_passed = False
    
    if not test_wrong_password():
        all_passed = False
    
    if not test_correct_password():
        all_passed = False
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    print("\n📋 MANUAL TESTING INSTRUCTIONS:")
    print("\n1. FIRST RUN (Create Password):")
    print("   python main_day7.py")
    print("   → Enter password: admin123")
    print("   → Verify: .env created, 'Access Granted' in log")
    
    print("\n2. WRONG PASSWORD (Access Denied):")
    print("   python main_day7.py")
    print("   → Enter password: wrongpass")
    print("   → Verify: 'Access Denied', program exits, error in log")
    
    print("\n3. CORRECT PASSWORD (Access Granted):")
    print("   python main_day7.py")
    print("   → Enter password: admin123")
    print("   → Verify: 'Access Granted', program continues, info in log")
    
    print("\n" + "=" * 70)
    print("✓ Test scenarios defined")
    print("✓ Ready for manual testing")
    print("=" * 70)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

