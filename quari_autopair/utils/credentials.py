"""Secure credential management for Quari Autopair system."""

import json
import base64
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class CredentialManager:
    """Manages secure storage and retrieval of credentials."""

    def __init__(self, credentials_path: Path):
        """
        Initialize credential manager.

        Args:
            credentials_path: Path to credentials JSON file
        """
        self.credentials_path = credentials_path
        self._credentials: Optional[Dict[str, Any]] = None

    def load_credentials(self) -> Dict[str, Any]:
        """
        Load credentials from file.

        Returns:
            Dictionary containing credentials

        Raises:
            FileNotFoundError: If credentials file not found
            ValueError: If credentials file is invalid
        """
        if not self.credentials_path.exists():
            raise FileNotFoundError(
                f"Credentials file not found: {self.credentials_path}\n"
                "Please place your Google service account credentials.json file in the correct location."
            )

        try:
            with open(self.credentials_path, 'r') as f:
                self._credentials = json.load(f)
            logger.info("Credentials loaded successfully")
            return self._credentials
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid credentials file format: {e}")
        except Exception as e:
            logger.error(f"Error loading credentials: {e}")
            raise

    def get_credentials(self) -> Dict[str, Any]:
        """
        Get credentials, loading if not already loaded.

        Returns:
            Dictionary containing credentials
        """
        if self._credentials is None:
            self.load_credentials()
        return self._credentials

    def validate_credentials(self) -> bool:
        """
        Validate that credentials have required fields for Google Service Account.

        Returns:
            True if credentials are valid, False otherwise
        """
        try:
            creds = self.get_credentials()

            required_fields = [
                'type',
                'project_id',
                'private_key_id',
                'private_key',
                'client_email',
                'client_id'
            ]

            for field in required_fields:
                if field not in creds:
                    logger.error(f"Missing required field in credentials: {field}")
                    return False

            if creds.get('type') != 'service_account':
                logger.error("Credentials type must be 'service_account'")
                return False

            logger.info("Credentials validation successful")
            return True

        except Exception as e:
            logger.error(f"Credential validation failed: {e}")
            return False

    @staticmethod
    def create_credentials_template(output_path: Path):
        """
        Create a template credentials file with instructions.

        Args:
            output_path: Path where template should be created
        """
        template = {
            "_instructions": [
                "This is a template file. Replace with your actual Google Service Account credentials.",
                "To get credentials:",
                "1. Go to Google Cloud Console (console.cloud.google.com)",
                "2. Create a new project or select existing one",
                "3. Enable Google Sheets API",
                "4. Go to 'APIs & Services' > 'Credentials'",
                "5. Create a new Service Account",
                "6. Generate and download JSON key",
                "7. Replace this file with the downloaded JSON key",
                "8. Share your Google Sheet with the service account email"
            ],
            "type": "service_account",
            "project_id": "your-project-id",
            "private_key_id": "your-private-key-id",
            "private_key": "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n",
            "client_email": "your-service-account@your-project.iam.gserviceaccount.com",
            "client_id": "your-client-id",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_x509_cert_url": "your-cert-url"
        }

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(template, f, indent=2)
            logger.info(f"Credentials template created at: {output_path}")
        except Exception as e:
            logger.error(f"Error creating credentials template: {e}")
            raise


class EncryptedCredentialManager(CredentialManager):
    """
    Extended credential manager with encryption support.

    NOTE: Basic implementation - for production use, consider using
    system keyring or hardware security module.
    """

    def __init__(self, credentials_path: Path, encryption_key: Optional[str] = None):
        """
        Initialize encrypted credential manager.

        Args:
            credentials_path: Path to credentials file
            encryption_key: Optional encryption key (for future enhancement)
        """
        super().__init__(credentials_path)
        self.encryption_key = encryption_key

    def encrypt_credentials(self, credentials: Dict[str, Any]) -> str:
        """
        Encrypt credentials using base64 encoding.

        NOTE: This is a simple obfuscation, not true encryption.
        For production, use proper encryption library like cryptography.

        Args:
            credentials: Credentials dictionary

        Returns:
            Encrypted credentials string
        """
        json_str = json.dumps(credentials)
        encoded = base64.b64encode(json_str.encode('utf-8'))
        return encoded.decode('utf-8')

    def decrypt_credentials(self, encrypted: str) -> Dict[str, Any]:
        """
        Decrypt credentials from base64 encoding.

        Args:
            encrypted: Encrypted credentials string

        Returns:
            Decrypted credentials dictionary
        """
        decoded = base64.b64decode(encrypted.encode('utf-8'))
        return json.loads(decoded.decode('utf-8'))
