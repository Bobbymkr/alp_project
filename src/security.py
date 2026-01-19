"""
Security Module for ALP
Version: 2.0 (Week 2 - Security Hardening)
Description: Password hashing, authentication, backup encryption, rate limiting
Follows RULE 4: NO PLAIN TEXT PASSWORDS
Week 2 Enhancements: Rate limiting, password strength validation, audit logging

Day 7: Foundational Security Functions
- hash_password: Hash passwords using bcrypt
- verify_password: Verify passwords against hashes
- derive_key: Derive encryption key from password
- encrypt_data: Encrypt data using Fernet
- decrypt_data: Decrypt data using Fernet
"""

import bcrypt
import os
import logging
import shutil
import zipfile
import re
import time
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any, List
from cryptography.fernet import Fernet
from datetime import datetime, timedelta
from collections import defaultdict


# ============================================================================
# DAY 7: FOUNDATIONAL SECURITY FUNCTIONS
# ============================================================================

def hash_password(plain_password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Day 7: Basic password hashing function.
    Uses bcrypt with automatic salt generation for secure password storage.
    
    Args:
        plain_password: Plain text password to hash
        
    Returns:
        Hashed password as string (base64 encoded)
        
    Example:
        >>> hashed = hash_password("mypassword")
        >>> len(hashed) > 50  # bcrypt hashes are long
        True
    """
    # Convert password to bytes
    password_bytes = plain_password.encode('utf-8')
    
    # Generate salt and hash using bcrypt
    # bcrypt.gensalt() automatically generates a secure random salt
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password_bytes, salt)
    
    # Return as string (bcrypt hash is base64 encoded)
    return hashed_bytes.decode('utf-8')


def verify_password(plain_password: str, hashed: str) -> bool:
    """
    Verify a password against a hash.
    
    Day 7: Basic password verification function.
    Uses bcrypt to securely verify passwords without storing plain text.
    
    Args:
        plain_password: Plain text password to verify
        hashed: Previously hashed password (from hash_password)
        
    Returns:
        True if password matches, False otherwise
        
    Example:
        >>> hashed = hash_password("mypassword")
        >>> verify_password("mypassword", hashed)
        True
        >>> verify_password("wrongpassword", hashed)
        False
    """
    try:
        # Convert inputs to bytes
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed.encode('utf-8')
        
        # Use bcrypt to verify password
        # bcrypt.checkpw automatically handles salt extraction
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        # If anything goes wrong, return False (fail-secure)
        return False


def derive_key(password: str) -> str:
    """
    Derive an encryption key from a password.
    
    Day 7: Key derivation function for backup encryption.
    Uses SHA256 to create a deterministic key from the password.
    This key will be used to encrypt backup files.
    
    Args:
        password: Plain text password
        
    Returns:
        SHA256 hash of the password as hexadecimal string (64 characters)
        
    Example:
        >>> key = derive_key("mypassword")
        >>> len(key) == 64  # SHA256 produces 64 hex characters
        True
        >>> key == derive_key("mypassword")  # Deterministic
        True
    """
    # Use SHA256 to hash the password
    # This creates a deterministic 256-bit key
    key_hash = hashlib.sha256(password.encode('utf-8'))
    return key_hash.hexdigest()


def encrypt_data(data_bytes: bytes, password_key: str) -> bytes:
    """
    Encrypt data using Fernet symmetric encryption.
    
    Day 7: Data encryption function for backup protection.
    Uses the derived key from derive_key() to create a Fernet cipher.
    
    Args:
        data_bytes: Raw data to encrypt (bytes)
        password_key: Key derived from password (from derive_key)
        
    Returns:
        Encrypted data as bytes
        
    Example:
        >>> key = derive_key("mypassword")
        >>> data = b"secret data"
        >>> encrypted = encrypt_data(data, key)
        >>> encrypted != data  # Data is encrypted
        True
    """
    # Fernet requires a URL-safe base64-encoded 32-byte key
    # We need to convert the hex key to bytes and then to base64
    import base64
    
    # Convert hex key to bytes (32 bytes for Fernet)
    key_bytes = bytes.fromhex(password_key)
    
    # Fernet needs exactly 32 bytes, pad or truncate if needed
    if len(key_bytes) > 32:
        key_bytes = key_bytes[:32]
    elif len(key_bytes) < 32:
        # Pad with zeros if needed (shouldn't happen with SHA256)
        key_bytes = key_bytes + b'\x00' * (32 - len(key_bytes))
    
    # Encode to URL-safe base64 (Fernet requirement)
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    
    # Create Fernet cipher and encrypt
    fernet = Fernet(fernet_key)
    encrypted = fernet.encrypt(data_bytes)
    
    return encrypted


def decrypt_data(encrypted_bytes: bytes, password_key: str) -> bytes:
    """
    Decrypt data using Fernet symmetric encryption.
    
    Day 7: Data decryption function for backup restoration.
    Uses the same key derivation as encrypt_data to decrypt.
    
    Args:
        encrypted_bytes: Encrypted data (from encrypt_data)
        password_key: Key derived from password (from derive_key)
        
    Returns:
        Decrypted data as bytes
        
    Raises:
        Exception: If decryption fails (wrong key or corrupted data)
        
    Example:
        >>> key = derive_key("mypassword")
        >>> data = b"secret data"
        >>> encrypted = encrypt_data(data, key)
        >>> decrypted = decrypt_data(encrypted, key)
        >>> decrypted == data
        True
    """
    # Fernet requires a URL-safe base64-encoded 32-byte key
    import base64
    
    # Convert hex key to bytes (32 bytes for Fernet)
    key_bytes = bytes.fromhex(password_key)
    
    # Fernet needs exactly 32 bytes, pad or truncate if needed
    if len(key_bytes) > 32:
        key_bytes = key_bytes[:32]
    elif len(key_bytes) < 32:
        # Pad with zeros if needed (shouldn't happen with SHA256)
        key_bytes = key_bytes + b'\x00' * (32 - len(key_bytes))
    
    # Encode to URL-safe base64 (Fernet requirement)
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    
    # Create Fernet cipher and decrypt
    fernet = Fernet(fernet_key)
    decrypted = fernet.decrypt(encrypted_bytes)
    
    return decrypted


# ============================================================================
# WEEK 1+: ADVANCED SECURITY MANAGER CLASS
# ============================================================================


class SecurityManager:
    """
    Manages authentication and encryption for the ALP system.
    Week 2: Enhanced with rate limiting, password strength validation, and audit logging.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the security manager.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logging.getLogger('ALP.Security')
        
        # Get security settings from config
        security_config = config.get('security', {})
        self.password_hash_file = security_config.get('password_hash_file', 
                                                       'data/.password_hash')
        self.backup_encryption_enabled = security_config.get('backup_encryption_enabled', 
                                                              True)
        self.require_authentication = security_config.get('require_authentication', 
                                                           True)
        
        # Week 2: Rate limiting settings
        self.max_login_attempts = security_config.get('max_login_attempts', 3)
        self.lockout_duration = security_config.get('lockout_duration_seconds', 300)  # 5 minutes
        self.login_attempts = defaultdict(list)  # Track login attempts by IP/session
        self.locked_until = None
        
        # Week 2: Password strength requirements
        self.min_password_length = security_config.get('min_password_length', 8)
        self.require_uppercase = security_config.get('require_uppercase', True)
        self.require_lowercase = security_config.get('require_lowercase', True)
        self.require_digit = security_config.get('require_digit', True)
        self.require_special = security_config.get('require_special', False)
        
        # Week 2: Audit logging
        self.audit_log_file = security_config.get('audit_log_file', 'logs/security_audit.log')
        self._setup_audit_logging()
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(self.password_hash_file), exist_ok=True)
    
    def _setup_audit_logging(self) -> None:
        """
        Setup dedicated audit logging for security events.
        Week 2: Enhanced security monitoring.
        """
        try:
            os.makedirs(os.path.dirname(self.audit_log_file), exist_ok=True)
            
            # Create audit logger
            self.audit_logger = logging.getLogger('ALP.Security.Audit')
            self.audit_logger.setLevel(logging.INFO)
            
            # Create file handler for audit log
            handler = logging.FileHandler(self.audit_log_file)
            handler.setLevel(logging.INFO)
            
            # Create formatter
            formatter = logging.Formatter(
                '%(asctime)s | %(levelname)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            
            # Add handler if not already added
            if not self.audit_logger.handlers:
                self.audit_logger.addHandler(handler)
                
        except Exception as e:
            self.logger.error(f"Error setting up audit logging: {e}")
    
    def _audit_log(self, event: str, details: str = "") -> None:
        """
        Log a security event to the audit log.
        
        Args:
            event: Type of security event
            details: Additional details about the event
        """
        try:
            # Ensure audit logger is set up
            if not hasattr(self, 'audit_logger') or self.audit_logger is None:
                self._setup_audit_logging()
            
            message = f"{event}"
            if details:
                message += f" | {details}"
            
            # Also write directly to file to ensure it's captured
            os.makedirs(os.path.dirname(self.audit_log_file), exist_ok=True)
            with open(self.audit_log_file, 'a') as f:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"{timestamp} | INFO | {message}\n")
                
        except Exception as e:
            self.logger.error(f"Error writing to audit log: {e}")
    
    def hash_password(self, password: str) -> bytes:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            Hashed password as bytes
        """
        # Convert password to bytes
        password_bytes = password.encode('utf-8')
        
        # Generate salt and hash
        salt = bcrypt.gensalt(rounds=12)  # 12 rounds is secure and fast
        hashed = bcrypt.hashpw(password_bytes, salt)
        
        self.logger.info("Password hashed successfully")
        return hashed
    
    def verify_password(self, password: str, hashed_password: bytes) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            password: Plain text password to verify
            hashed_password: Stored hash to check against
            
        Returns:
            True if password matches, False otherwise
        """
        try:
            password_bytes = password.encode('utf-8')
            result = bcrypt.checkpw(password_bytes, hashed_password)
            
            if result:
                self.logger.info("Password verification successful")
            else:
                self.logger.warning("Password verification failed")
            
            return result
        except Exception as e:
            self.logger.error(f"Error during password verification: {e}")
            return False
    
    def is_first_run(self) -> bool:
        """
        Check if this is the first run (no password set).
        
        Returns:
            True if no password file exists, False otherwise
        """
        return not os.path.exists(self.password_hash_file)
    
    def validate_password_strength(self, password: str) -> tuple[bool, List[str]]:
        """
        Validate password strength against security requirements.
        Week 2: Enhanced password validation.
        
        Args:
            password: Password to validate
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check minimum length
        if len(password) < self.min_password_length:
            errors.append(f"Password must be at least {self.min_password_length} characters")
        
        # Check for uppercase
        if self.require_uppercase and not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")
        
        # Check for lowercase
        if self.require_lowercase and not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")
        
        # Check for digit
        if self.require_digit and not re.search(r'\d', password):
            errors.append("Password must contain at least one digit")
        
        # Check for special character
        if self.require_special and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            errors.append("Password must contain at least one special character")
        
        is_valid = len(errors) == 0
        
        if is_valid:
            self._audit_log("PASSWORD_VALIDATION", "Password meets strength requirements")
        else:
            self._audit_log("PASSWORD_VALIDATION_FAILED", f"Errors: {', '.join(errors)}")
        
        return is_valid, errors
    
    def set_master_password(self, password: str) -> bool:
        """
        Set the master password for the system.
        Only works on first run.
        Week 2: Enhanced with password strength validation.
        
        Args:
            password: Master password to set
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_first_run():
            self.logger.error("Cannot set password - password already exists")
            self._audit_log("PASSWORD_SET_FAILED", "Password already exists")
            return False
        
        # Week 2: Validate password strength
        is_valid, errors = self.validate_password_strength(password)
        if not is_valid:
            for error in errors:
                self.logger.error(error)
            return False
        
        try:
            hashed = self.hash_password(password)
            
            # Save to file
            with open(self.password_hash_file, 'wb') as f:
                f.write(hashed)
            
            # Set file permissions (read/write for owner only)
            os.chmod(self.password_hash_file, 0o600)
            
            self.logger.info("Master password set successfully")
            self._audit_log("PASSWORD_SET_SUCCESS", "Master password created")
            return True
        except Exception as e:
            self.logger.error(f"Error setting master password: {e}")
            self._audit_log("PASSWORD_SET_ERROR", str(e))
            return False
    
    def is_locked_out(self) -> bool:
        """
        Check if the system is currently locked due to failed login attempts.
        Week 2: Rate limiting implementation.
        
        Returns:
            True if locked out, False otherwise
        """
        if self.locked_until is None:
            return False
        
        if datetime.now() < self.locked_until:
            return True
        
        # Lockout period expired, reset
        self.locked_until = None
        self.login_attempts.clear()
        self._audit_log("LOCKOUT_EXPIRED", "Login lockout period ended")
        return False
    
    def record_failed_login(self) -> None:
        """
        Record a failed login attempt and check if lockout is needed.
        Week 2: Rate limiting implementation.
        """
        session_id = "default"  # In production, use actual session/IP
        current_time = datetime.now()
        
        # Add failed attempt
        self.login_attempts[session_id].append(current_time)
        
        # Clean up old attempts (older than lockout duration)
        cutoff_time = current_time - timedelta(seconds=self.lockout_duration)
        self.login_attempts[session_id] = [
            t for t in self.login_attempts[session_id] if t > cutoff_time
        ]
        
        # Check if we need to lock out
        if len(self.login_attempts[session_id]) >= self.max_login_attempts:
            self.locked_until = current_time + timedelta(seconds=self.lockout_duration)
            self.logger.warning(f"Too many failed login attempts. Locked out until {self.locked_until}")
            self._audit_log("LOCKOUT_TRIGGERED", 
                          f"Max attempts ({self.max_login_attempts}) reached. Locked for {self.lockout_duration}s")
    
    def authenticate(self, password: str) -> bool:
        """
        Authenticate a user with the master password.
        Week 2: Enhanced with rate limiting and audit logging.
        
        Args:
            password: Password to verify
            
        Returns:
            True if authentication successful, False otherwise
        """
        # Week 2: Check if locked out
        if self.is_locked_out():
            remaining = (self.locked_until - datetime.now()).seconds
            self.logger.error(f"System locked. Try again in {remaining} seconds")
            self._audit_log("AUTH_ATTEMPT_WHILE_LOCKED", f"Remaining: {remaining}s")
            return False
        
        if self.is_first_run():
            self.logger.error("No password set - cannot authenticate")
            self._audit_log("AUTH_FAILED", "No password set")
            return False
        
        try:
            # Read stored hash
            with open(self.password_hash_file, 'rb') as f:
                stored_hash = f.read()
            
            result = self.verify_password(password, stored_hash)
            
            if result:
                # Successful login - clear failed attempts
                self.login_attempts.clear()
                self._audit_log("AUTH_SUCCESS", "User authenticated successfully")
            else:
                # Failed login - record attempt
                self.record_failed_login()
                self._audit_log("AUTH_FAILED", "Invalid password")
            
            return result
        except Exception as e:
            self.logger.error(f"Error during authentication: {e}")
            self._audit_log("AUTH_ERROR", str(e))
            return False
    
    def generate_encryption_key(self) -> bytes:
        """
        Generate a new encryption key for backups.
        
        Returns:
            Encryption key as bytes
        """
        return Fernet.generate_key()
    
    def encrypt_file(self, input_path: str, output_path: str, key: bytes) -> bool:
        """
        Encrypt a file using Fernet symmetric encryption.
        
        Args:
            input_path: Path to file to encrypt
            output_path: Path for encrypted output
            key: Encryption key
            
        Returns:
            True if successful, False otherwise
        """
        try:
            fernet = Fernet(key)
            
            # Read input file
            with open(input_path, 'rb') as f:
                data = f.read()
            
            # Encrypt
            encrypted_data = fernet.encrypt(data)
            
            # Write encrypted file
            with open(output_path, 'wb') as f:
                f.write(encrypted_data)
            
            self.logger.info(f"File encrypted: {input_path} -> {output_path}")
            return True
        except Exception as e:
            self.logger.error(f"Error encrypting file: {e}")
            return False
    
    def decrypt_file(self, input_path: str, output_path: str, key: bytes) -> bool:
        """
        Decrypt a file using Fernet symmetric encryption.
        
        Args:
            input_path: Path to encrypted file
            output_path: Path for decrypted output
            key: Decryption key
            
        Returns:
            True if successful, False otherwise
        """
        try:
            fernet = Fernet(key)
            
            # Read encrypted file
            with open(input_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Decrypt
            decrypted_data = fernet.decrypt(encrypted_data)
            
            # Write decrypted file
            with open(output_path, 'wb') as f:
                f.write(decrypted_data)
            
            self.logger.info(f"File decrypted: {input_path} -> {output_path}")
            return True
        except Exception as e:
            self.logger.error(f"Error decrypting file: {e}")
            return False
    
    def create_backup(self, source_dir: str, backup_name: str) -> Optional[str]:
        """
        Create an encrypted backup of a directory.
        Implements RULE 5: BACKUP FIRST
        
        Args:
            source_dir: Directory to backup
            backup_name: Name for the backup file
            
        Returns:
            Path to backup file if successful, None otherwise
        """
        try:
            # Get backup directory from config
            backup_dir = self.config.get('paths', {}).get('backups_dir', 'data/backups')
            os.makedirs(backup_dir, exist_ok=True)
            
            # Create timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Create temporary zip file
            temp_zip = os.path.join(backup_dir, f"temp_{backup_name}_{timestamp}.zip")
            
            self.logger.info(f"Creating backup of {source_dir}...")
            
            # Compress directory
            with zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(source_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, source_dir)
                        zipf.write(file_path, arcname)
            
            # Encrypt if enabled
            if self.backup_encryption_enabled:
                encrypted_backup = os.path.join(backup_dir, 
                                                f"{backup_name}_{timestamp}.enc")
                
                # Generate encryption key (in production, this should be derived from master password)
                key = self.generate_encryption_key()
                
                # Save key alongside backup (in production, store this securely)
                key_file = encrypted_backup + ".key"
                with open(key_file, 'wb') as f:
                    f.write(key)
                
                # Encrypt the zip file
                if self.encrypt_file(temp_zip, encrypted_backup, key):
                    # Remove temporary zip
                    os.remove(temp_zip)
                    
                    self.logger.info(f"Encrypted backup created: {encrypted_backup}")
                    return encrypted_backup
                else:
                    return None
            else:
                # Just use the zip file
                final_backup = os.path.join(backup_dir, 
                                             f"{backup_name}_{timestamp}.zip")
                os.rename(temp_zip, final_backup)
                
                self.logger.info(f"Backup created: {final_backup}")
                return final_backup
                
        except Exception as e:
            self.logger.error(f"Error creating backup: {e}")
            return None
    
    def verify_backup_exists(self, backup_path: str) -> bool:
        """
        Verify that a backup file exists.
        Part of RULE 5: BACKUP FIRST
        
        Args:
            backup_path: Path to backup file
            
        Returns:
            True if backup exists and is valid, False otherwise
        """
        if not os.path.exists(backup_path):
            self.logger.error(f"Backup file does not exist: {backup_path}")
            return False
        
        if os.path.getsize(backup_path) == 0:
            self.logger.error(f"Backup file is empty: {backup_path}")
            return False
        
        self.logger.info(f"Backup verified: {backup_path}")
        return True
    
    def cleanup_old_backups(self, max_backups: int = 5) -> None:
        """
        Remove old backups, keeping only the most recent ones.
        
        Args:
            max_backups: Maximum number of backups to keep
        """
        try:
            backup_dir = self.config.get('paths', {}).get('backups_dir', 'data/backups')
            
            if not os.path.exists(backup_dir):
                return
            
            # Get all backup files
            backups = []
            for filename in os.listdir(backup_dir):
                if filename.endswith('.enc') or filename.endswith('.zip'):
                    filepath = os.path.join(backup_dir, filename)
                    mtime = os.path.getmtime(filepath)
                    backups.append((filepath, mtime))
            
            # Sort by modification time (newest first)
            backups.sort(key=lambda x: x[1], reverse=True)
            
            # Remove old backups
            for filepath, _ in backups[max_backups:]:
                os.remove(filepath)
                # Also remove associated key file if it exists
                key_file = filepath + ".key"
                if os.path.exists(key_file):
                    os.remove(key_file)
                
                self.logger.info(f"Removed old backup: {filepath}")
                self._audit_log("BACKUP_CLEANUP", f"Removed: {os.path.basename(filepath)}")
                
        except Exception as e:
            self.logger.error(f"Error cleaning up old backups: {e}")
    
    def validate_file_permissions(self, filepath: str, expected_mode: int = 0o600) -> bool:
        """
        Validate that a file has the correct permissions.
        Week 2: Security hardening - file permission validation.
        Note: On Windows, this checks file existence and readability.
        
        Args:
            filepath: Path to file to check
            expected_mode: Expected permission mode (default: 0o600 - owner read/write only)
            
        Returns:
            True if permissions are correct, False otherwise
        """
        try:
            if not os.path.exists(filepath):
                self.logger.error(f"File does not exist: {filepath}")
                return False
            
            # On Windows, os.chmod doesn't work the same way as Unix
            # We'll check if file exists and is readable/writable
            import platform
            if platform.system() == 'Windows':
                # On Windows, just verify file is accessible
                if os.access(filepath, os.R_OK) and os.access(filepath, os.W_OK):
                    self.logger.info(f"File permissions validated (Windows): {filepath}")
                    return True
                else:
                    self.logger.warning(f"File not accessible: {filepath}")
                    self._audit_log("PERMISSION_MISMATCH", f"File: {filepath} not accessible")
                    return False
            else:
                # Unix-like systems: check actual permissions
                current_mode = os.stat(filepath).st_mode & 0o777
                
                if current_mode != expected_mode:
                    self.logger.warning(
                        f"Incorrect permissions on {filepath}: "
                        f"expected {oct(expected_mode)}, got {oct(current_mode)}"
                    )
                    self._audit_log("PERMISSION_MISMATCH", 
                                  f"File: {filepath}, Expected: {oct(expected_mode)}, Got: {oct(current_mode)}")
                    return False
                
                self.logger.info(f"File permissions validated: {filepath}")
                return True
            
        except Exception as e:
            self.logger.error(f"Error validating file permissions: {e}")
            return False
    
    def get_security_status(self) -> Dict[str, Any]:
        """
        Get current security status and statistics.
        Week 2: Security monitoring and reporting.
        
        Returns:
            Dictionary with security status information
        """
        status = {
            'password_set': not self.is_first_run(),
            'locked_out': self.is_locked_out(),
            'failed_attempts': sum(len(attempts) for attempts in self.login_attempts.values()),
            'backup_encryption_enabled': self.backup_encryption_enabled,
            'authentication_required': self.require_authentication,
            'password_file_exists': os.path.exists(self.password_hash_file),
            'audit_log_exists': os.path.exists(self.audit_log_file)
        }
        
        # Check password file permissions if it exists
        if status['password_file_exists']:
            status['password_file_secure'] = self.validate_file_permissions(
                self.password_hash_file, 0o600
            )
        
        return status


if __name__ == "__main__":
    # Test security module
    print("Testing Security Module...")
    
    # Create test config
    test_config = {
        'security': {
            'password_hash_file': 'data/.test_password_hash',
            'backup_encryption_enabled': True,
            'require_authentication': True
        },
        'paths': {
            'backups_dir': 'data/backups'
        }
    }
    
    # Initialize security manager
    sm = SecurityManager(test_config)
    
    # Test password hashing
    test_password = "TestPassword123"
    hashed = sm.hash_password(test_password)
    print(f"[PASS] Password hashed: {len(hashed)} bytes")
    
    # Test password verification
    if sm.verify_password(test_password, hashed):
        print("[PASS] Password verification successful")
    else:
        print("✗ Password verification failed")
    
    # Test wrong password
    if not sm.verify_password("WrongPassword", hashed):
        print("[PASS] Wrong password correctly rejected")
    
    print("\nSecurity module tests completed!")

