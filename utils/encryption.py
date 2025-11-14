"""Encryption utilities for sensitive data."""
from cryptography.fernet import Fernet
from utils.config import config


class Encryptor:
    """Handles encryption and decryption of sensitive data."""
    
    def __init__(self):
        """Initialize encryptor with key from config."""
        key = config.ENCRYPTION_KEY
        if not key:
            # Generate a key for development
            key = Fernet.generate_key().decode()
            print(f"WARNING: Using generated encryption key: {key}")
            print("WARNING: Set ENCRYPTION_KEY in .env for production!")
        
        if isinstance(key, str):
            key = key.encode()
        
        self.cipher = Fernet(key)
    
    def encrypt(self, data: str) -> str:
        """Encrypt string data.
        
        Args:
            data: String to encrypt
            
        Returns:
            Encrypted string (base64 encoded)
        """
        if not data:
            return ""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt encrypted string.
        
        Args:
            encrypted_data: Encrypted string (base64 encoded)
            
        Returns:
            Decrypted string
        """
        if not encrypted_data:
            return ""
        return self.cipher.decrypt(encrypted_data.encode()).decode()


encryptor = Encryptor()

