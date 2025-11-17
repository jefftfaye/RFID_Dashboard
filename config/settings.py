"""
Configuration settings for Jarvis AI Assistant
"""
import os
import secrets
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from cryptography.fernet import Fernet


class Settings(BaseSettings):
    """Application settings with environment variable support"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # === Application Settings ===
    app_name: str = "Jarvis AI Assistant"
    app_version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # === Security ===
    secret_key: str = secrets.token_urlsafe(32)
    encryption_key: Optional[str] = None
    session_timeout: int = 3600

    # === Database ===
    database_url: str = "sqlite+aiosqlite:///./data/jarvis.db"

    # === AI Configuration ===
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    ai_provider: str = "anthropic"  # openai or anthropic
    ai_model: str = "claude-3-5-sonnet-20241022"

    # === Gmail Configuration ===
    gmail_enabled: bool = False
    gmail_client_id: Optional[str] = None
    gmail_client_secret: Optional[str] = None
    gmail_refresh_token: Optional[str] = None
    gmail_check_interval: int = 300

    # === Outlook Configuration ===
    outlook_enabled: bool = False
    outlook_client_id: Optional[str] = None
    outlook_client_secret: Optional[str] = None
    outlook_tenant_id: Optional[str] = None
    outlook_refresh_token: Optional[str] = None

    # === Email Forwarding Fallback ===
    forward_email_enabled: bool = False
    forward_email_address: Optional[str] = None

    # === Google Tasks ===
    google_tasks_enabled: bool = False
    google_tasks_client_id: Optional[str] = None
    google_tasks_client_secret: Optional[str] = None
    google_tasks_refresh_token: Optional[str] = None

    # === Google Calendar ===
    google_calendar_enabled: bool = False
    google_calendar_ics_url: Optional[str] = None

    # === Whoop Integration ===
    whoop_enabled: bool = False
    whoop_username: Optional[str] = None
    whoop_password: Optional[str] = None

    # === QuickBooks ===
    quickbooks_enabled: bool = False
    quickbooks_client_id: Optional[str] = None
    quickbooks_client_secret: Optional[str] = None
    quickbooks_realm_id: Optional[str] = None
    quickbooks_refresh_token: Optional[str] = None

    # === Communication ===
    slack_enabled: bool = False
    slack_webhook_url: Optional[str] = None

    discord_enabled: bool = False
    discord_webhook_url: Optional[str] = None

    teams_enabled: bool = False
    teams_webhook_url: Optional[str] = None

    # === Feature Flags ===
    enable_email_auto_draft: bool = False
    enable_task_auto_create: bool = True
    enable_invoice_auto_generate: bool = False
    enable_morning_brief: bool = True
    enable_health_scheduling: bool = False

    # === Rate Limiting ===
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_period: int = 60

    # === Logging ===
    log_level: str = "INFO"
    log_file: str = "logs/jarvis.log"

    @property
    def fernet(self) -> Fernet:
        """Get or generate Fernet encryption key"""
        if not self.encryption_key:
            self.encryption_key = Fernet.generate_key().decode()
        return Fernet(self.encryption_key.encode())

    def encrypt_value(self, value: str) -> str:
        """Encrypt a string value"""
        return self.fernet.encrypt(value.encode()).decode()

    def decrypt_value(self, encrypted_value: str) -> str:
        """Decrypt an encrypted string"""
        return self.fernet.decrypt(encrypted_value.encode()).decode()

    @property
    def is_setup_complete(self) -> bool:
        """Check if initial setup is complete"""
        # At minimum, we need AI provider configured
        if self.ai_provider == "openai":
            return self.openai_api_key is not None
        elif self.ai_provider == "anthropic":
            return self.anthropic_api_key is not None
        return False

    @property
    def has_email_configured(self) -> bool:
        """Check if at least one email source is configured"""
        return (
            (self.gmail_enabled and self.gmail_client_id) or
            (self.outlook_enabled and self.outlook_client_id) or
            (self.forward_email_enabled and self.forward_email_address)
        )


# Global settings instance
settings = Settings()

# Ensure required directories exist
Path("data").mkdir(exist_ok=True)
Path("logs").mkdir(exist_ok=True)
Path("config").mkdir(exist_ok=True)
