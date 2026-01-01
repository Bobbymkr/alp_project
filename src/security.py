"""
Security Module for ALP
Version: 1.0
Description: Password hashing, authentication, and backup encryption
Follows RULE 4: NO PLAIN TEXT PASSWORDS
"""

import bcrypt
import os
import logging
import shutil
import zipfile
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from datetime import datetime


class SecurityManager:
    """
    Manages authentication and encryption for the ALP system.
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
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(self.password_hash_file), exist_ok=True)
    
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
    
    def set_master_password(self, password: str) -> bool:
        """
        Set the master password for the system.
        Only works on first run.
        
        Args:
            password: Master password to set
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_first_run():
            self.logger.error("Cannot set password - password already exists")
            return False
        
        if len(password) < 8:
            self.logger.error("Password must be at least 8 characters")
            return False
        
        try:
            hashed = self.hash_password(password)
            
            # Save to file
            with open(self.password_hash_file, 'wb') as f:
                f.write(hashed)
            
            # Set file permissions (read/write for owner only)
            os.chmod(self.password_hash_file, 0o600)
            
            self.logger.info("Master password set successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error setting master password: {e}")
            return False
    
    def authenticate(self, password: str) -> bool:
        """
        Authenticate a user with the master password.
        
        Args:
            password: Password to verify
            
        Returns:
            True if authentication successful, False otherwise
        """
        if self.is_first_run():
            self.logger.error("No password set - cannot authenticate")
            return False
        
        try:
            # Read stored hash
            with open(self.password_hash_file, 'rb') as f:
                stored_hash = f.read()
            
            return self.verify_password(password, stored_hash)
        except Exception as e:
            self.logger.error(f"Error during authentication: {e}")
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
                
        except Exception as e:
            self.logger.error(f"Error cleaning up old backups: {e}")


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
    print(f"✓ Password hashed: {len(hashed)} bytes")
    
    # Test password verification
    if sm.verify_password(test_password, hashed):
        print("✓ Password verification successful")
    else:
        print("✗ Password verification failed")
    
    # Test wrong password
    if not sm.verify_password("WrongPassword", hashed):
        print("✓ Wrong password correctly rejected")
    
    print("\nSecurity module tests completed!")

