"""Local storage management for Quari Autopair system."""

import json
import csv
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import threading

logger = logging.getLogger(__name__)


class StorageManager:
    """Manages local file storage for tags, SKUs, and offline data."""

    def __init__(self, data_directory: Path):
        """
        Initialize storage manager.

        Args:
            data_directory: Base directory for all data files
        """
        self.data_directory = Path(data_directory)
        self.data_directory.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

        logger.info(f"Storage initialized at: {self.data_directory}")

    def save_json(self, filename: str, data: Dict[str, Any]) -> bool:
        """
        Save data to JSON file.

        Args:
            filename: Name of file
            data: Dictionary to save

        Returns:
            True if successful, False otherwise
        """
        file_path = self.data_directory / filename

        try:
            with self._lock:
                # Write to temporary file first
                temp_path = file_path.with_suffix('.tmp')
                with open(temp_path, 'w') as f:
                    json.dump(data, f, indent=2)

                # Atomic rename
                temp_path.replace(file_path)

            logger.debug(f"Saved JSON to {filename}")
            return True

        except Exception as e:
            logger.error(f"Error saving JSON to {filename}: {e}")
            return False

    def load_json(self, filename: str, default: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Load data from JSON file.

        Args:
            filename: Name of file
            default: Default value if file doesn't exist or is invalid

        Returns:
            Dictionary from file or default
        """
        file_path = self.data_directory / filename

        if not file_path.exists():
            logger.debug(f"JSON file {filename} not found, using default")
            return default if default is not None else {}

        try:
            with self._lock:
                with open(file_path, 'r') as f:
                    data = json.load(f)
            logger.debug(f"Loaded JSON from {filename}")
            return data

        except Exception as e:
            logger.error(f"Error loading JSON from {filename}: {e}")
            return default if default is not None else {}

    def append_csv(self, filename: str, row: Dict[str, Any], create_if_missing: bool = True) -> bool:
        """
        Append row to CSV file.

        Args:
            filename: Name of CSV file
            row: Dictionary representing a row
            create_if_missing: Create file with headers if it doesn't exist

        Returns:
            True if successful, False otherwise
        """
        file_path = self.data_directory / filename

        try:
            with self._lock:
                file_exists = file_path.exists()

                # Determine if we need to write headers
                write_headers = not file_exists and create_if_missing

                with open(file_path, 'a', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=row.keys())

                    if write_headers:
                        writer.writeheader()

                    writer.writerow(row)

            logger.debug(f"Appended row to {filename}")
            return True

        except Exception as e:
            logger.error(f"Error appending to CSV {filename}: {e}")
            return False

    def read_csv(self, filename: str) -> List[Dict[str, Any]]:
        """
        Read all rows from CSV file.

        Args:
            filename: Name of CSV file

        Returns:
            List of dictionaries representing rows
        """
        file_path = self.data_directory / filename

        if not file_path.exists():
            logger.debug(f"CSV file {filename} not found")
            return []

        try:
            with self._lock:
                with open(file_path, 'r', newline='') as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)

            logger.debug(f"Read {len(rows)} rows from {filename}")
            return rows

        except Exception as e:
            logger.error(f"Error reading CSV {filename}: {e}")
            return []

    def clear_csv(self, filename: str) -> bool:
        """
        Clear contents of CSV file.

        Args:
            filename: Name of CSV file

        Returns:
            True if successful, False otherwise
        """
        file_path = self.data_directory / filename

        try:
            with self._lock:
                if file_path.exists():
                    file_path.unlink()
            logger.info(f"Cleared CSV file: {filename}")
            return True

        except Exception as e:
            logger.error(f"Error clearing CSV {filename}: {e}")
            return False

    def backup_file(self, filename: str) -> bool:
        """
        Create a backup of a file with timestamp.

        Args:
            filename: Name of file to backup

        Returns:
            True if successful, False otherwise
        """
        file_path = self.data_directory / filename

        if not file_path.exists():
            logger.warning(f"Cannot backup {filename}: file not found")
            return False

        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            backup_path = self.data_directory / "backups" / backup_name

            backup_path.parent.mkdir(exist_ok=True)

            with self._lock:
                import shutil
                shutil.copy2(file_path, backup_path)

            logger.info(f"Created backup: {backup_name}")
            return True

        except Exception as e:
            logger.error(f"Error creating backup of {filename}: {e}")
            return False

    def get_file_path(self, filename: str) -> Path:
        """
        Get full path for a filename.

        Args:
            filename: Name of file

        Returns:
            Full path to file
        """
        return self.data_directory / filename

    def file_exists(self, filename: str) -> bool:
        """
        Check if file exists.

        Args:
            filename: Name of file

        Returns:
            True if file exists, False otherwise
        """
        return (self.data_directory / filename).exists()
