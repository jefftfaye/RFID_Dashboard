"""Google Sheets data synchronization module."""

import logging
import threading
import time
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class DataSync:
    """Manages synchronization with Google Sheets."""

    def __init__(
        self,
        spreadsheet_id: str,
        credentials_path: Path,
        data_sheet: str = "Sheet1",
        sku_sheet: str = "SKUs"
    ):
        """
        Initialize data sync.

        Args:
            spreadsheet_id: Google Sheets ID
            credentials_path: Path to service account credentials
            data_sheet: Name of sheet for data logging
            sku_sheet: Name of sheet for SKU mappings
        """
        self.spreadsheet_id = spreadsheet_id
        self.credentials_path = credentials_path
        self.data_sheet = data_sheet
        self.sku_sheet = sku_sheet

        self.client = None
        self.spreadsheet = None
        self.connected = False

        self.offline_queue: List[Dict[str, Any]] = []
        self._lock = threading.Lock()

        logger.info(f"DataSync initialized for spreadsheet: {spreadsheet_id}")

    def connect(self) -> bool:
        """
        Connect to Google Sheets API.

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            import gspread
            from google.oauth2.service_account import Credentials

            # Define scopes
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]

            # Load credentials
            credentials = Credentials.from_service_account_file(
                str(self.credentials_path),
                scopes=scopes
            )

            # Authorize client
            self.client = gspread.authorize(credentials)

            # Open spreadsheet
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)

            self.connected = True
            logger.info("Successfully connected to Google Sheets")
            return True

        except FileNotFoundError:
            logger.error(f"Credentials file not found: {self.credentials_path}")
            self.connected = False
            return False

        except Exception as e:
            logger.error(f"Failed to connect to Google Sheets: {e}")
            self.connected = False
            return False

    def disconnect(self):
        """Disconnect from Google Sheets."""
        self.client = None
        self.spreadsheet = None
        self.connected = False
        logger.info("Disconnected from Google Sheets")

    def append_row(self, row_data: Dict[str, Any], retry: bool = True) -> bool:
        """
        Append a row to the data sheet.

        Args:
            row_data: Dictionary containing row data
            retry: Whether to queue offline if connection fails

        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.connected:
                if not self.connect():
                    if retry:
                        self._queue_offline(row_data)
                    return False

            # Get worksheet
            worksheet = self.spreadsheet.worksheet(self.data_sheet)

            # Convert row_data to list in specific order
            row = self._format_data_row(row_data)

            # Append row
            worksheet.append_row(row)

            logger.debug(f"Appended row to Google Sheets: {row_data.get('tag_id')}")
            return True

        except Exception as e:
            logger.error(f"Error appending row to Google Sheets: {e}")
            if retry:
                self._queue_offline(row_data)
            return False

    def _format_data_row(self, row_data: Dict[str, Any]) -> List:
        """
        Format row data dictionary into list for spreadsheet.

        Args:
            row_data: Dictionary with row data

        Returns:
            List of values in correct order
        """
        # Expected columns: Timestamp, Unit Name, Unit Number, Tag ID, Event Type, SKU, Description
        return [
            row_data.get('timestamp', ''),
            row_data.get('unit_name', ''),
            row_data.get('unit_number', ''),
            row_data.get('tag_id', ''),
            row_data.get('event_type', ''),
            row_data.get('sku', ''),
            row_data.get('description', '')
        ]

    def fetch_sku_mapping(self) -> Optional[List[Dict[str, str]]]:
        """
        Fetch SKU mapping from Google Sheets.

        Returns:
            List of dictionaries with Tag ID, SKU, Description or None if failed
        """
        try:
            if not self.connected:
                if not self.connect():
                    logger.warning("Cannot fetch SKU mapping: not connected")
                    return None

            # Get worksheet
            worksheet = self.spreadsheet.worksheet(self.sku_sheet)

            # Get all records
            records = worksheet.get_all_records()

            logger.info(f"Fetched {len(records)} SKU records from Google Sheets")
            return records

        except Exception as e:
            logger.error(f"Error fetching SKU mapping: {e}")
            return None

    def sync_offline_queue(self) -> int:
        """
        Sync queued offline data to Google Sheets.

        Returns:
            Number of rows successfully synced
        """
        with self._lock:
            if not self.offline_queue:
                return 0

            synced = 0
            failed_items = []

            for item in self.offline_queue:
                if self.append_row(item, retry=False):
                    synced += 1
                else:
                    failed_items.append(item)

            # Update queue with only failed items
            self.offline_queue = failed_items

            if synced > 0:
                logger.info(f"Synced {synced} offline records to Google Sheets")

            if failed_items:
                logger.warning(f"{len(failed_items)} offline records still pending")

            return synced

    def _queue_offline(self, row_data: Dict[str, Any]):
        """
        Queue data for offline storage.

        Args:
            row_data: Dictionary containing row data
        """
        with self._lock:
            self.offline_queue.append(row_data)
            logger.info(f"Queued offline: {len(self.offline_queue)} items pending")

    def get_offline_queue_size(self) -> int:
        """
        Get number of items in offline queue.

        Returns:
            Queue size
        """
        with self._lock:
            return len(self.offline_queue)

    def clear_offline_queue(self):
        """Clear the offline queue."""
        with self._lock:
            count = len(self.offline_queue)
            self.offline_queue.clear()
        logger.info(f"Cleared offline queue ({count} items)")

    def is_connected(self) -> bool:
        """
        Check if connected to Google Sheets.

        Returns:
            True if connected, False otherwise
        """
        return self.connected

    def test_connection(self) -> bool:
        """
        Test connection to Google Sheets.

        Returns:
            True if connection works, False otherwise
        """
        try:
            if not self.connected:
                return self.connect()

            # Try to access spreadsheet
            _ = self.spreadsheet.sheet1
            logger.info("Connection test successful")
            return True

        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def ensure_headers(self) -> bool:
        """
        Ensure data sheet has correct headers.

        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.connected:
                if not self.connect():
                    return False

            worksheet = self.spreadsheet.worksheet(self.data_sheet)

            # Expected headers
            headers = [
                'Timestamp',
                'Unit Name',
                'Unit Number',
                'Tag ID',
                'Event Type',
                'SKU',
                'Description'
            ]

            # Check if headers exist
            first_row = worksheet.row_values(1)

            if not first_row or first_row != headers:
                # Set headers
                worksheet.update('A1:G1', [headers])
                logger.info("Updated spreadsheet headers")

            return True

        except Exception as e:
            logger.error(f"Error ensuring headers: {e}")
            return False


class BackgroundSync:
    """Background thread for periodic syncing."""

    def __init__(self, data_sync: DataSync, sync_interval: int = 60):
        """
        Initialize background sync.

        Args:
            data_sync: DataSync instance to use
            sync_interval: Seconds between sync attempts
        """
        self.data_sync = data_sync
        self.sync_interval = sync_interval
        self.running = False
        self.thread: Optional[threading.Thread] = None

        logger.info(f"BackgroundSync initialized: interval={sync_interval}s")

    def start(self):
        """Start background syncing."""
        if self.running:
            logger.warning("Background sync already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.thread.start()
        logger.info("Started background sync thread")

    def stop(self):
        """Stop background syncing."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5.0)
            self.thread = None
        logger.info("Stopped background sync thread")

    def _sync_loop(self):
        """Main sync loop (runs in background thread)."""
        while self.running:
            try:
                # Attempt to sync offline queue
                if self.data_sync.get_offline_queue_size() > 0:
                    logger.info("Attempting to sync offline queue...")
                    synced = self.data_sync.sync_offline_queue()
                    if synced > 0:
                        logger.info(f"Synced {synced} offline records")

            except Exception as e:
                logger.error(f"Error in sync loop: {e}")

            # Wait for next interval
            time.sleep(self.sync_interval)

        logger.info("Sync loop exited")
