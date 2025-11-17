#!/usr/bin/env python3
"""
Main entry point for Quari RFID Autopair - Android version.

Uses Kivy GUI for Android deployment.
"""

import sys
import logging
import time
import threading
from pathlib import Path

# Add quari_autopair to path
sys.path.insert(0, str(Path(__file__).parent))

from quari_autopair.utils import Config, setup_logger, CredentialManager
from quari_autopair.core import (
    StorageManager,
    TagManager,
    SKUManager,
    RFIDReader,
    DataSync,
)
from quari_autopair.gui.kivy_gui import QuariApp


class QuariAutopairAndroid:
    """Main application controller for Android."""

    def __init__(self, config_path: str = None):
        """
        Initialize application.

        Args:
            config_path: Optional path to config file
        """
        # Load configuration
        self.config = Config(config_path)

        # Setup logging
        log_path = self.config.get_log_directory() / self.config['storage']['log_file']
        self.logger = setup_logger(
            name='quari_autopair',
            log_file=log_path,
            level=logging.INFO
        )

        self.logger.info("=" * 60)
        self.logger.info("Quari RFID Autopair - Android Edition")
        self.logger.info("=" * 60)

        # Initialize components
        self.storage = StorageManager(self.config.get_data_directory())
        self.sku_manager = SKUManager()
        self.tag_manager = TagManager(
            checkout_timeout=self.config['timeouts']['checkout_seconds'],
            unit_name=self.config['unit']['name'],
            unit_number=self.config['unit']['number']
        )

        # Setup RFID reader
        self.rfid_reader = RFIDReader(
            host=self.config['rfid_reader']['ip'],
            port=self.config['rfid_reader']['port'],
            retry_delay=self.config['rfid_reader']['retry_delay']
        )

        # Setup data sync
        creds_path = self.config.get_credentials_path()
        self.data_sync = DataSync(
            spreadsheet_id=self.config['google_sheets']['spreadsheet_id'],
            credentials_path=creds_path,
            data_sheet=self.config['google_sheets']['data_sheet'],
            sku_sheet=self.config['google_sheets']['sku_sheet']
        )

        # Setup Kivy app
        self.app = QuariApp()

        # Background threads
        self.timeout_thread = None
        self.sku_refresh_thread = None
        self.connection_status_thread = None
        self.running = False

        # Setup callbacks
        self._setup_callbacks()

        # Load persisted state
        self._load_state()

        # Request Android permissions
        self._request_permissions()

    def _request_permissions(self):
        """Request necessary Android permissions."""
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([
                Permission.INTERNET,
                Permission.ACCESS_NETWORK_STATE,
                Permission.WRITE_EXTERNAL_STORAGE,
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WAKE_LOCK
            ])
            self.logger.info("Android permissions requested")
        except ImportError:
            # Not on Android
            pass
        except Exception as e:
            self.logger.warning(f"Error requesting permissions: {e}")

    def _setup_callbacks(self):
        """Setup callbacks between components."""
        # RFID reader callback
        self.rfid_reader.on_tag_detected = self._on_tag_detected

        # Tag manager callbacks
        self.tag_manager.on_check_in = self._on_check_in
        self.tag_manager.on_check_out = self._on_check_out

        # Kivy app callbacks
        self.app.on_update = self._get_active_tags
        self.app.on_close = self.shutdown

    def _load_state(self):
        """Load persisted state from storage."""
        # Load tag memory
        tag_memory_file = self.config['storage']['tag_memory_file']
        tag_memory = self.storage.load_json(tag_memory_file)
        if tag_memory:
            self.tag_manager.load_state(tag_memory)
            self.logger.info(f"Loaded tag memory: {self.tag_manager.get_active_count()} active tags")

        # Load SKU cache
        sku_cache_file = self.config['storage']['sku_cache_file']
        sku_cache = self.storage.load_json(sku_cache_file)
        if sku_cache:
            self.sku_manager.load_cache(sku_cache)
            self.logger.info(f"Loaded SKU cache: {self.sku_manager.get_mapping_count()} entries")

    def _save_state(self):
        """Save current state to storage."""
        # Save tag memory
        tag_memory = self.tag_manager.save_state()
        self.storage.save_json(self.config['storage']['tag_memory_file'], tag_memory)

        # Save SKU cache
        sku_cache = self.sku_manager.save_cache()
        self.storage.save_json(self.config['storage']['sku_cache_file'], sku_cache)

        self.logger.debug("State saved")

    def _on_tag_detected(self, tag_id: str):
        """
        Handle tag detection from RFID reader.

        Args:
            tag_id: Detected tag ID
        """
        # Lookup SKU
        sku, description = self.sku_manager.lookup(tag_id)

        # Process tag
        self.tag_manager.process_tag(tag_id, sku, description)

    def _on_check_in(self, event):
        """
        Handle check-in event.

        Args:
            event: TagEvent instance
        """
        self.logger.info(f"Check-in: {event.tag_id} - {event.sku}")

        # Log to Google Sheets
        self._log_event(event)

        # Save state
        self._save_state()

    def _on_check_out(self, event):
        """
        Handle check-out event.

        Args:
            event: TagEvent instance
        """
        self.logger.info(f"Check-out: {event.tag_id} - {event.sku}")

        # Log to Google Sheets
        self._log_event(event)

        # Save state
        self._save_state()

    def _log_event(self, event):
        """
        Log event to Google Sheets and local storage.

        Args:
            event: TagEvent instance
        """
        row_data = event.to_dict()

        # Attempt to send to Google Sheets
        success = self.data_sync.append_row(row_data)

        # Also save to local CSV
        self.storage.append_csv(self.config['storage']['data_file'], row_data)

        if not success:
            # Will be queued for offline sync
            self.logger.warning("Event queued for offline sync")

    def _get_active_tags(self):
        """
        Get current active tags for GUI update.

        Returns:
            List of active tags
        """
        return self.tag_manager.get_active_tags()

    def _timeout_check_loop(self):
        """Background thread for checking tag timeouts."""
        check_interval = self.config['timeouts']['timeout_check_seconds']

        while self.running:
            try:
                # Check for timed out tags
                checkout_events = self.tag_manager.check_timeouts()

                # Events are already logged via callback

            except Exception as e:
                self.logger.error(f"Error in timeout check: {e}")

            time.sleep(check_interval)

        self.logger.info("Timeout check loop exited")

    def _sku_refresh_loop(self):
        """Background thread for refreshing SKU mappings."""
        refresh_interval = self.config['timeouts']['sku_refresh_seconds']

        # Initial fetch
        time.sleep(5)  # Wait a bit for everything to start
        self._refresh_sku_mapping()

        while self.running:
            time.sleep(refresh_interval)

            try:
                self._refresh_sku_mapping()
            except Exception as e:
                self.logger.error(f"Error refreshing SKU mapping: {e}")

        self.logger.info("SKU refresh loop exited")

    def _refresh_sku_mapping(self):
        """Refresh SKU mapping from Google Sheets."""
        self.logger.info("Refreshing SKU mapping...")

        sheet_data = self.data_sync.fetch_sku_mapping()

        if sheet_data:
            self.sku_manager.update_from_sheet_data(sheet_data)

            # Save cache
            sku_cache = self.sku_manager.save_cache()
            self.storage.save_json(self.config['storage']['sku_cache_file'], sku_cache)

            self.logger.info(f"SKU mapping refreshed: {self.sku_manager.get_mapping_count()} entries")
        else:
            self.logger.warning("Failed to refresh SKU mapping")

    def _update_connection_status(self):
        """Periodically update GUI with connection status."""
        while self.running:
            try:
                rfid_status = self.rfid_reader.is_connected()
                sheets_status = self.data_sync.is_connected()

                self.app.update_connection_status(rfid_status, sheets_status)

            except Exception as e:
                self.logger.error(f"Error updating connection status: {e}")

            time.sleep(5)  # Update every 5 seconds

    def start_background_services(self):
        """Start background services before GUI."""
        self.logger.info("Starting Quari Autopair background services...")

        self.running = True

        # Start RFID reader
        self.logger.info("Starting RFID reader...")
        self.rfid_reader.start_reading()

        # Connect to Google Sheets
        self.logger.info("Connecting to Google Sheets...")
        if self.data_sync.connect():
            self.logger.info("Connected to Google Sheets")
            # Ensure headers
            self.data_sync.ensure_headers()
        else:
            self.logger.warning("Failed to connect to Google Sheets - will operate offline")

        # Start background threads
        self.logger.info("Starting background threads...")

        self.timeout_thread = threading.Thread(
            target=self._timeout_check_loop,
            daemon=True
        )
        self.timeout_thread.start()

        self.sku_refresh_thread = threading.Thread(
            target=self._sku_refresh_loop,
            daemon=True
        )
        self.sku_refresh_thread.start()

        self.connection_status_thread = threading.Thread(
            target=self._update_connection_status,
            daemon=True
        )
        self.connection_status_thread.start()

        self.logger.info("Background services started successfully")

    def start(self):
        """Start the application."""
        # Start background services
        self.start_background_services()

        # Run Kivy app (blocking)
        self.logger.info("Starting Kivy GUI...")
        self.app.run()

    def shutdown(self):
        """Shutdown the application."""
        self.logger.info("Shutting down...")

        self.running = False

        # Stop RFID reader
        self.rfid_reader.stop_reading()
        self.rfid_reader.disconnect()

        # Save final state
        self._save_state()

        # Sync any offline data
        if self.data_sync.get_offline_queue_size() > 0:
            self.logger.info("Syncing offline data...")
            self.data_sync.sync_offline_queue()

        self.logger.info("Shutdown complete")


def main():
    """Main entry point."""
    # Get config path from command line if provided
    config_path = None
    if len(sys.argv) > 1:
        config_path = sys.argv[1]

    # Create and start application
    app = QuariAutopairAndroid(config_path)

    try:
        app.start()
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        app.shutdown()


if __name__ == "__main__":
    main()
