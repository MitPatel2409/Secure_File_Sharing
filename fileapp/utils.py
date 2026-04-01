import os
import hashlib
from pathlib import Path
from cryptography.fernet import Fernet
from django.conf import settings
from dotenv import load_dotenv, set_key

class FileEncryptor:
    ENV_KEY_NAME = "FERNET_KEY"

    @classmethod
    def _env_file_path(cls):
        return Path(settings.BASE_DIR) / '.env'
    
    @classmethod
    def initialize(cls):
        """Initialize the encryption key if it doesn't exist"""
        env_path = cls._env_file_path()
        if not env_path.exists():
            env_path.touch()

        load_dotenv(dotenv_path=env_path)
        if not os.getenv(cls.ENV_KEY_NAME):
            cls.generate_key()

    @classmethod
    def generate_key(cls):
        """Generate a new Fernet key and save it to .env"""
        env_path = cls._env_file_path()
        key = Fernet.generate_key()
        set_key(str(env_path), cls.ENV_KEY_NAME, key.decode())
        os.environ[cls.ENV_KEY_NAME] = key.decode()
        return key

    @classmethod
    def get_key(cls):
        """Get the encryption key, generating if necessary"""
        cls.initialize()
        key = os.getenv(cls.ENV_KEY_NAME)
        if isinstance(key, str):
            key = key.encode()
        return key

    @classmethod
    def encrypt_file(cls, file_path):
        """Encrypt a file and return its hash"""
        try:
            key = cls.get_key()
            fernet = Fernet(key)
            
            # Read the original file
            with open(file_path, 'rb') as file:
                file_data = file.read()
            
            # Calculate hash of original data
            file_hash = hashlib.sha256(file_data).hexdigest()
            
            # Encrypt the data
            encrypted_data = fernet.encrypt(file_data)
            
            # Write encrypted data back to file
            with open(file_path, 'wb') as file:
                file.write(encrypted_data)
            
            return file_hash
            
        except Exception as e:
            raise Exception(f"Encryption failed: {str(e)}")

    @classmethod
    def decrypt_file(cls, file_path):
        """Decrypt a file and return decrypted bytes and its hash"""
        try:
            key = cls.get_key()
            fernet = Fernet(key)
            
            # Read the encrypted file
            with open(file_path, 'rb') as file:
                encrypted_data = file.read()
            
            # Decrypt the data
            decrypted_data = fernet.decrypt(encrypted_data)

            # Calculate hash of decrypted data
            decrypted_hash = hashlib.sha256(decrypted_data).hexdigest()

            return decrypted_data, decrypted_hash
            
        except Exception as e:
            raise Exception(f"Decryption failed: {str(e)}")