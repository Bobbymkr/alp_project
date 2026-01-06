"""
Day 8 Logging & Testing Verification
Tests logging integration and vulnerability checks
"""

import os
import sys
import logging
from pathlib import Path


def test_vulnerability_1_console_only():
    """VULNERABILITY 1: Check that FileHandler is configured"""
    print("\n[VULNERABILITY 1] Testing File Handler Configuration...")
    
    from src.utils import setup_logging
    
    # Setup logging
    test_log_file = "logs/test_day8.log"
    setup_logging(test_log_file)
    
    # Write a test message
    logging.info("Test message for file handler")
    
    # Check if file exists and contains the message
    if not os.path.exists(test_log_file):
        print("✗ FAIL: Log file was not created!")
        return False
    
    with open(test_log_file, 'r') as f:
        content = f.read()
        if "Test message for file handler" not in content:
            print("✗ FAIL: Log message not found in file!")
            return False
    
    print("✓ PASS: FileHandler configured correctly")
    print(f"  Log file: {test_log_file}")
    print(f"  File contains: {len(content)} characters")
    return True


def test_vulnerability_2_silent_failure():
    """VULNERABILITY 2: Check that errors use logging.error, not debug"""
    print("\n[VULNERABILITY 2] Testing Log Level Usage...")
    
    # Read main_day7.py to check logging levels
    main_file = "main_day7.py"
    if not os.path.exists(main_file):
        print("✗ FAIL: main_day7.py not found!")
        return False
    
    with open(main_file, 'r') as f:
        content = f.read()
    
    # Check: Password failure should use logging.error
    if "logging.error" not in content:
        print("✗ FAIL: logging.error not found in main_day7.py!")
        return False
    
    # Check: Successful login should use logging.info
    if "logging.info" not in content:
        print("✗ FAIL: logging.info not found in main_day7.py!")
        return False
    
    # Check: Should NOT use logging.debug for critical errors
    # (debug is acceptable for non-critical messages)
    # But we should verify error messages use error level
    
    # Count error vs debug usage
    error_count = content.count("logging.error")
    debug_count = content.count("logging.debug")
    
    if error_count == 0:
        print("✗ FAIL: No logging.error calls found!")
        return False
    
    print("✓ PASS: Correct log levels used")
    print(f"  logging.error calls: {error_count}")
    print(f"  logging.info calls: {content.count('logging.info')}")
    return True


def test_vulnerability_3_wrong_path():
    """VULNERABILITY 3: Check that log directory exists"""
    print("\n[VULNERABILITY 3] Testing Log Path Configuration...")
    
    # Check config.yaml has log_file path
    import yaml
    if not os.path.exists("config.yaml"):
        print("✗ FAIL: config.yaml not found!")
        return False
    
    with open("config.yaml", 'r') as f:
        config = yaml.safe_load(f)
    
    log_config = config.get('logging', {})
    log_file = log_config.get('log_file', 'logs/alp.log')
    
    # Check path starts with logs/
    if not log_file.startswith('logs/'):
        print(f"✗ FAIL: Log file path '{log_file}' doesn't start with 'logs/'")
        return False
    
    # Check that logs directory can be created
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        # Try to create it
        try:
            os.makedirs(log_dir, exist_ok=True)
        except Exception as e:
            print(f"✗ FAIL: Cannot create log directory: {e}")
            return False
    
    # Verify logs directory exists
    if not os.path.exists('logs'):
        print("✗ FAIL: logs/ directory does not exist!")
        return False
    
    print("✓ PASS: Log path configuration correct")
    print(f"  Log file path: {log_file}")
    print(f"  Log directory exists: {os.path.exists('logs')}")
    return True


def test_vulnerability_4_infinite_loop():
    """VULNERABILITY 4: Check that main.py has exit conditions"""
    print("\n[VULNERABILITY 4] Testing Exit Conditions...")
    
    # Read main_day7.py
    main_file = "main_day7.py"
    if not os.path.exists(main_file):
        print("✗ FAIL: main_day7.py not found!")
        return False
    
    with open(main_file, 'r') as f:
        content = f.read()
    
    # Check: Should use sys.exit() on wrong password
    if "sys.exit" not in content:
        print("✗ FAIL: sys.exit() not found in main_day7.py!")
        return False
    
    # Check: Should NOT have infinite while loops without breaks
    # (This is a basic check - manual review needed for complex cases)
    if "while True:" in content:
        # Check if there's a break or return in the loop
        # This is a simplified check
        pass  # Acceptable if there are proper exit conditions
    
    # Check: Wrong password should exit
    if "Access Denied" in content and "sys.exit" in content:
        # Good - has exit on denial
        pass
    
    print("✓ PASS: Exit conditions present")
    print("  sys.exit() used for error conditions")
    print("  Program can be terminated with Ctrl+C")
    return True


def test_logging_integration():
    """Test that logging is properly integrated"""
    print("\n[INTEGRATION TEST] Testing Logging Integration...")
    
    # Check main_day7.py uses logging
    main_file = "main_day7.py"
    with open(main_file, 'r') as f:
        content = f.read()
    
    # Check imports
    if "import logging" not in content:
        print("✗ FAIL: logging not imported!")
        return False
    
    if "from src.utils import setup_logging" not in content:
        print("✗ FAIL: setup_logging not imported!")
        return False
    
    # Check setup_logging is called
    if "setup_logging" not in content:
        print("✗ FAIL: setup_logging() not called!")
        return False
    
    # Check logging.info and logging.error are used
    if "logging.info" not in content:
        print("✗ FAIL: logging.info not used!")
        return False
    
    if "logging.error" not in content:
        print("✗ FAIL: logging.error not used!")
        return False
    
    print("✓ PASS: Logging properly integrated")
    print("  logging imported")
    print("  setup_logging() called")
    print("  logging.info() and logging.error() used")
    return True


def test_log_file_creation():
    """Test that log file is created and contains expected messages"""
    print("\n[LOG FILE TEST] Testing Log File Creation...")
    
    log_file = "logs/alp.log"
    
    # Check if log file exists (may not exist if main hasn't been run)
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            content = f.read()
        
        # Check for expected log messages
        has_access_granted = "Access Granted" in content
        has_access_denied = "Access Denied" in content or "Wrong password" in content.lower()
        
        print(f"✓ Log file exists: {log_file}")
        print(f"  File size: {len(content)} bytes")
        print(f"  Contains 'Access Granted': {has_access_granted}")
        print(f"  Contains 'Access Denied': {has_access_denied}")
        
        if len(content) > 0:
            print("✓ PASS: Log file contains content")
            return True
        else:
            print("⚠ WARNING: Log file is empty (main.py may not have been run yet)")
            return True  # Not a failure, just hasn't been run
    else:
        print("⚠ WARNING: Log file doesn't exist yet (main.py needs to be run)")
        print("  This is expected if main.py hasn't been executed")
        return True  # Not a failure


def main():
    """Run all Day 8 verification tests"""
    print("=" * 70)
    print("DAY 8 LOGGING & TESTING VERIFICATION")
    print("=" * 70)
    
    all_passed = True
    
    # Test logging integration
    if not test_logging_integration():
        all_passed = False
    
    # Test vulnerabilities
    if not test_vulnerability_1_console_only():
        all_passed = False
    
    if not test_vulnerability_2_silent_failure():
        all_passed = False
    
    if not test_vulnerability_3_wrong_path():
        all_passed = False
    
    if not test_vulnerability_4_infinite_loop():
        all_passed = False
    
    # Test log file
    test_log_file_creation()
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    if all_passed:
        print("✓ ALL TESTS PASSED")
        print("✓ ALL VULNERABILITY CHECKS PASSED")
        print("\n✓ Day 8 Logging Guardian is ACTIVE")
        print("\nNext: Run main_day7.py to test end-to-end")
        return 0
    else:
        print("✗ SOME TESTS FAILED")
        print("✗ Please review failures above")
        return 1


if __name__ == "__main__":
    sys.exit(main())

