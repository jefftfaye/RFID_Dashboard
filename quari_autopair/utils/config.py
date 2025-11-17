"""Configuration management for Quari Autopair system."""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class Config:
    """Manages application configuration from JSON file."""

    DEFAULT_CONFIG = {
        "unit": {
            "name": "Quari 1",
            "number": "1"
        },
        "rfid_reader": {
            "ip": "192.168.1.133",
            "port": 2022,
            "retry_delay": 60,
            "buffer_size": 1024
        },
        "google_sheets": {
            "spreadsheet_id": "15VrcGnfnkJJR6PRIss9tWl_cGTnjKKK5UfwFA55y7C8",
            "data_sheet": "Sheet1",
            "sku_sheet": "SKUs",
            "credentials_file": "credentials.json"
        },
        "timeouts": {
            "checkout_seconds": 60,
            "sku_refresh_seconds": 300,
            "timeout_check_seconds": 10,
            "status_update_seconds": 1
        },
        "storage": {
            "data_directory": "auto",
            "cache_file": "offline_cache.csv",
            "sku_cache_file": "sku_cache.json",
            "tag_memory_file": "tag_memory.json",
            "data_file": "data_all.csv",
            "log_file": "quari_autopair.log"
        },
        "camera": {
            "enabled": False,
            "script_path": ""
        },
        "gui": {
            "window_title": "Quari RFID Autopair",
            "update_interval_ms": 1000,
            "max_display_items": 20,
            "fullscreen": False
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            config_path: Path to config.json file. If None, searches standard locations.
        """
        self.config_path = self._find_config_path(config_path)
        self.config: Dict[str, Any] = {}
        self._load_config()
        self._setup_paths()

    def _find_config_path(self, config_path: Optional[str]) -> Path:
        """
        Find configuration file path.

        Args:
            config_path: Explicit path to config file

        Returns:
            Path to configuration file
        """
        if config_path:
            return Path(config_path)

        # Search standard locations
        search_paths = [
            Path.cwd() / "config.json",
            Path.cwd() / "quari_autopair" / "config.json",
            Path.home() / "quari" / "config.json",
            Path("/home/pi/quari/config.json"),
        ]

        # Android data directory
        if sys.platform == 'android':
            try:
                from android.storage import app_storage_path
                search_paths.insert(0, Path(app_storage_path()) / "config.json")
            except ImportError:
                pass

        for path in search_paths:
            if path.exists():
                logger.info(f"Found config file at: {path}")
                return path

        # Default to current directory
        default_path = Path.cwd() / "config.json"
        logger.warning(f"No config file found, will create default at: {default_path}")
        return default_path

    def _load_config(self):
        """Load configuration from file or create default."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                logger.info(f"Loaded configuration from {self.config_path}")

                # Merge with defaults for any missing keys
                self.config = self._merge_with_defaults(self.config)
            except Exception as e:
                logger.error(f"Error loading config: {e}")
                logger.info("Using default configuration")
                self.config = self.DEFAULT_CONFIG.copy()
        else:
            logger.info("Creating default configuration")
            self.config = self.DEFAULT_CONFIG.copy()
            self.save()

    def _merge_with_defaults(self, config: Dict) -> Dict:
        """Merge loaded config with defaults for missing keys."""
        result = self.DEFAULT_CONFIG.copy()

        def deep_merge(base: Dict, override: Dict) -> Dict:
            """Recursively merge dictionaries."""
            merged = base.copy()
            for key, value in override.items():
                if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                    merged[key] = deep_merge(merged[key], value)
                else:
                    merged[key] = value
            return merged

        return deep_merge(result, config)

    def _setup_paths(self):
        """Setup and create necessary directory paths."""
        data_dir = self.get_data_directory()

        # Create data directory if it doesn't exist
        data_dir.mkdir(parents=True, exist_ok=True)

        # Create logs directory
        log_dir = data_dir / "logs"
        log_dir.mkdir(exist_ok=True)

        logger.info(f"Data directory: {data_dir}")
        logger.info(f"Logs directory: {log_dir}")

    def get_data_directory(self) -> Path:
        """
        Get the data directory path based on platform and configuration.

        Returns:
            Path to data directory
        """
        data_dir_setting = self.config['storage']['data_directory']

        if data_dir_setting != "auto":
            return Path(data_dir_setting)

        # Auto-detect based on platform
        if sys.platform == 'android':
            try:
                from android.storage import app_storage_path
                return Path(app_storage_path()) / "data"
            except ImportError:
                pass

        # Check if running as pi user on Linux
        if os.name == 'posix' and os.getenv('USER') == 'pi':
            return Path.home() / "quari" / "data"

        # Default to current directory
        return Path.cwd() / "data"

    def get_log_directory(self) -> Path:
        """Get the logs directory path."""
        return self.get_data_directory() / "logs"

    def get_file_path(self, file_key: str) -> Path:
        """
        Get full path for a storage file.

        Args:
            file_key: Key in storage config (e.g., 'cache_file', 'sku_cache_file')

        Returns:
            Full path to the file
        """
        filename = self.config['storage'].get(file_key, '')
        if not filename:
            raise ValueError(f"No filename configured for key: {file_key}")

        return self.get_data_directory() / filename

    def get_credentials_path(self) -> Path:
        """Get path to Google credentials file."""
        creds_file = self.config['google_sheets']['credentials_file']

        # Check if absolute path
        creds_path = Path(creds_file)
        if creds_path.is_absolute() and creds_path.exists():
            return creds_path

        # Check relative to config file
        relative_to_config = self.config_path.parent / creds_file
        if relative_to_config.exists():
            return relative_to_config

        # Check in data directory
        in_data_dir = self.get_data_directory() / creds_file
        if in_data_dir.exists():
            return in_data_dir

        # Check in current directory
        in_cwd = Path.cwd() / creds_file
        if in_cwd.exists():
            return in_cwd

        # Default to data directory even if doesn't exist
        logger.warning(f"Credentials file not found: {creds_file}")
        return in_data_dir

    def get(self, *keys: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.

        Args:
            *keys: Configuration keys path (e.g., 'rfid_reader', 'ip')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default
        return value

    def set(self, *keys: str, value: Any):
        """
        Set configuration value using dot notation.

        Args:
            *keys: Configuration keys path
            value: Value to set
        """
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def save(self):
        """Save current configuration to file."""
        try:
            # Ensure parent directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            raise

    def __getitem__(self, key: str) -> Any:
        """Allow dictionary-style access to config."""
        return self.config[key]

    def __setitem__(self, key: str, value: Any):
        """Allow dictionary-style setting of config."""
        self.config[key] = value
