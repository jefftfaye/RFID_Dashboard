"""RFID reader communication module for CFID CF810."""

import socket
import logging
import threading
import time
from typing import Optional, Callable
from queue import Queue

logger = logging.getLogger(__name__)


class RFIDReader:
    """Manages connection and communication with CFID CF810 RFID reader."""

    def __init__(
        self,
        host: str,
        port: int,
        retry_delay: int = 60,
        buffer_size: int = 1024
    ):
        """
        Initialize RFID reader.

        Args:
            host: IP address of RFID reader
            port: Port number of RFID reader
            retry_delay: Seconds to wait between reconnection attempts
            buffer_size: Socket buffer size in bytes
        """
        self.host = host
        self.port = port
        self.retry_delay = retry_delay
        self.buffer_size = buffer_size

        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.running = False

        self.read_thread: Optional[threading.Thread] = None
        self.tag_queue: Queue = Queue()

        # Callbacks
        self.on_tag_detected: Optional[Callable[[str], None]] = None
        self.on_connection_change: Optional[Callable[[bool], None]] = None

        logger.info(f"RFID Reader configured: {host}:{port}")

    def connect(self) -> bool:
        """
        Connect to RFID reader.

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            if self.socket:
                self.disconnect()

            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5.0)  # 5 second timeout for connection
            self.socket.connect((self.host, self.port))

            # Switch to non-blocking mode for reading
            self.socket.settimeout(1.0)

            self.connected = True
            logger.info(f"Connected to RFID reader at {self.host}:{self.port}")

            if self.on_connection_change:
                try:
                    self.on_connection_change(True)
                except Exception as e:
                    logger.error(f"Error in connection callback: {e}")

            return True

        except Exception as e:
            logger.error(f"Failed to connect to RFID reader: {e}")
            self.connected = False

            if self.on_connection_change:
                try:
                    self.on_connection_change(False)
                except Exception as e:
                    logger.error(f"Error in connection callback: {e}")

            return False

    def disconnect(self):
        """Disconnect from RFID reader."""
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                logger.error(f"Error closing socket: {e}")
            finally:
                self.socket = None
                self.connected = False
                logger.info("Disconnected from RFID reader")

    def start_reading(self):
        """Start reading tags in background thread."""
        if self.running:
            logger.warning("Already reading tags")
            return

        self.running = True
        self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
        self.read_thread.start()
        logger.info("Started RFID reading thread")

    def stop_reading(self):
        """Stop reading tags."""
        self.running = False
        if self.read_thread:
            self.read_thread.join(timeout=5.0)
            self.read_thread = None
        logger.info("Stopped RFID reading thread")

    def _read_loop(self):
        """Main reading loop (runs in background thread)."""
        while self.running:
            # Ensure connected
            if not self.connected:
                logger.info("Attempting to connect to RFID reader...")
                if self.connect():
                    logger.info("Successfully connected")
                else:
                    logger.warning(f"Connection failed, retrying in {self.retry_delay}s")
                    time.sleep(self.retry_delay)
                    continue

            # Read data
            try:
                data = self.socket.recv(self.buffer_size)

                if not data:
                    # Connection closed by remote host
                    logger.warning("Connection closed by RFID reader")
                    self.connected = False
                    self.disconnect()
                    continue

                # Process received data
                self._process_data(data)

            except socket.timeout:
                # Normal timeout, just continue
                continue

            except Exception as e:
                logger.error(f"Error reading from RFID reader: {e}")
                self.connected = False
                self.disconnect()
                time.sleep(self.retry_delay)

        logger.info("Read loop exited")

    def _process_data(self, data: bytes):
        """
        Process data received from RFID reader.

        Args:
            data: Raw bytes from socket
        """
        try:
            # Decode data
            text = data.decode('utf-8', errors='ignore').strip()

            if not text:
                return

            # Split by newlines in case multiple tags sent at once
            lines = text.split('\n')

            for line in lines:
                line = line.strip()
                if line:
                    # Extract tag ID (format may vary by reader)
                    tag_id = self._extract_tag_id(line)

                    if tag_id:
                        logger.debug(f"Tag detected: {tag_id}")
                        self.tag_queue.put(tag_id)

                        # Trigger callback
                        if self.on_tag_detected:
                            try:
                                self.on_tag_detected(tag_id)
                            except Exception as e:
                                logger.error(f"Error in tag detection callback: {e}")

        except Exception as e:
            logger.error(f"Error processing RFID data: {e}")

    def _extract_tag_id(self, data: str) -> Optional[str]:
        """
        Extract tag ID from reader data.

        Args:
            data: Data string from reader

        Returns:
            Tag ID or None if invalid
        """
        # Remove any non-alphanumeric characters except spaces and dashes
        # This may need adjustment based on actual reader output format
        tag_id = ''.join(c for c in data if c.isalnum() or c in ' -_')
        tag_id = tag_id.strip()

        if tag_id:
            return tag_id
        return None

    def get_next_tag(self, timeout: Optional[float] = None) -> Optional[str]:
        """
        Get next tag from queue (blocking).

        Args:
            timeout: Timeout in seconds, None for blocking

        Returns:
            Tag ID or None if timeout
        """
        try:
            return self.tag_queue.get(timeout=timeout)
        except:
            return None

    def has_tags(self) -> bool:
        """
        Check if there are tags in the queue.

        Returns:
            True if tags available, False otherwise
        """
        return not self.tag_queue.empty()

    def is_connected(self) -> bool:
        """
        Check if currently connected to reader.

        Returns:
            True if connected, False otherwise
        """
        return self.connected

    def is_running(self) -> bool:
        """
        Check if reading thread is running.

        Returns:
            True if running, False otherwise
        """
        return self.running

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_reading()
        self.disconnect()
