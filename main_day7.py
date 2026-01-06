"""
ALP Main Entry Point - Day 8 Version
The Guardian: Password-protected system gate with logging
Follows Day 7 security + Day 8 logging instructions
"""

import os
import sys
import yaml
import logging
from getpass import getpass
from src.security import hash_password, verify_password
from src.utils import setup_logging


def load_config():
    """
    Load configuration from config.yaml.
    
    Returns:
        Configuration dictionary
    """
    config_path = "config.yaml"
    if not os.path.exists(config_path):
        # Note: Can't use logging here because logging isn't set up yet
        # This will be logged after setup_logging is called
        return None
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def is_first_run(secret_key_path: str) -> bool:
    """
    Check if this is the first run (no password hash exists).
    
    Args:
        secret_key_path: Path to the .env file containing password hash
        
    Returns:
        True if first run, False otherwise
    """
    return not os.path.exists(secret_key_path)


def save_password_hash(password_hash: str, secret_key_path: str) -> bool:
    """
    Save password hash to .env file.
    
    Args:
        password_hash: Hashed password string
        secret_key_path: Path to save the hash
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(secret_key_path) if os.path.dirname(secret_key_path) else '.', exist_ok=True)
        
        # Write hash to file
        with open(secret_key_path, 'w') as f:
            f.write(password_hash)
        
        # Set restrictive permissions (Unix/Linux)
        try:
            os.chmod(secret_key_path, 0o600)  # Owner read/write only
        except:
            pass  # Windows doesn't support chmod, that's okay
        
        return True
    except Exception as e:
        logging.error(f"Failed to save password hash: {e}")
        return False


def load_password_hash(secret_key_path: str) -> str:
    """
    Load password hash from .env file.
    
    Args:
        secret_key_path: Path to the .env file
        
    Returns:
        Password hash string, or empty string if file doesn't exist
    """
    try:
        if not os.path.exists(secret_key_path):
            return ""
        
        with open(secret_key_path, 'r') as f:
            return f.read().strip()
    except Exception as e:
        logging.error(f"Failed to load password hash: {e}")
        return ""


def main():
    """
    Main entry point with password gate and logging.
    Day 8: First line of defense with logging - password protection + audit trail.
    """
    # Load configuration first (needed for log path)
    config = load_config()
    if config is None:
        print("ERROR: Failed to load configuration. Exiting.")
        sys.exit(1)
    
    # Day 8: Setup logging at the start
    # Get log file path from config
    log_config = config.get('logging', {})
    log_file_path = log_config.get('log_file', 'logs/alp.log')
    setup_logging(log_file_path)
    
    # Now use logging instead of print
    logging.info("=" * 70)
    logging.info("AUTONOMOUS LEARNING PARTNER (ALP)")
    logging.info("=" * 70)
    logging.info("System starting...")
    
    # Get secret key path from config
    security_config = config.get('security', {})
    secret_key_path = security_config.get('secret_key_path', './.env')
    
    # Check if first run
    if is_first_run(secret_key_path):
        logging.info("FIRST RUN DETECTED")
        logging.info("Setting up system password...")
        print("FIRST RUN DETECTED")
        print("Setting up system password...")
        print()
        
        # Get password from user
        password = getpass("Enter system password: ")
        
        if not password:
            logging.error("Password cannot be empty!")
            print("ERROR: Password cannot be empty!")
            sys.exit(1)
        
        # Hash the password
        password_hash = hash_password(password)
        
        # Save hash to .env file
        if save_password_hash(password_hash, secret_key_path):
            logging.info("Password saved successfully")
            logging.info("System initialized")
            logging.info("Access Granted. System Online.")
            print("✓ Password saved successfully.")
            print("✓ System initialized.")
            print()
            print("Access Granted. System Online.")
        else:
            logging.error("Failed to save password")
            print("ERROR: Failed to save password. Exiting.")
            sys.exit(1)
    else:
        # Not first run - verify password
        stored_hash = load_password_hash(secret_key_path)
        
        if not stored_hash:
            logging.error("Password file exists but is empty")
            print("ERROR: Password file exists but is empty. Exiting.")
            sys.exit(1)
        
        # Get password from user
        password = getpass("Enter system password: ")
        
        # Verify password
        if verify_password(password, stored_hash):
            logging.info("Access Granted. System Online.")
            print("Access Granted. System Online.")
        else:
            logging.error("Access Denied - Wrong password")
            print("Access Denied")
            print("Exiting...")
            sys.exit(1)
    
    # If we get here, authentication was successful
    logging.info("System ready for operations.")
    print()
    print("=" * 70)
    print("System ready for operations.")
    print("=" * 70)


if __name__ == "__main__":
    main()

