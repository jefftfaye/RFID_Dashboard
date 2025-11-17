"""SKU management and Tag ID to SKU mapping."""

import logging
from typing import Dict, Optional, Tuple
import threading

logger = logging.getLogger(__name__)


class SKUManager:
    """Manages SKU lookup and caching for RFID tags."""

    def __init__(self):
        """Initialize SKU manager."""
        self.sku_mapping: Dict[str, Tuple[str, str]] = {}  # tag_id -> (sku, description)
        self._lock = threading.Lock()
        logger.info("SKU Manager initialized")

    def update_mapping(self, mapping: Dict[str, Tuple[str, str]]):
        """
        Update SKU mapping from external source.

        Args:
            mapping: Dictionary of tag_id -> (sku, description)
        """
        with self._lock:
            self.sku_mapping = mapping.copy()
        logger.info(f"SKU mapping updated: {len(self.sku_mapping)} entries")

    def update_from_sheet_data(self, sheet_data: list):
        """
        Update mapping from Google Sheets data.

        Expected format: List of dicts with keys 'Tag ID', 'SKU', 'Description'

        Args:
            sheet_data: List of dictionaries from Google Sheets
        """
        mapping = {}

        for row in sheet_data:
            try:
                tag_id = str(row.get('Tag ID', '')).strip()
                sku = str(row.get('SKU', '')).strip()
                description = str(row.get('Description', '')).strip()

                if tag_id:
                    # Handle empty SKU/description
                    sku = sku if sku else 'Unknown'
                    description = description if description else 'No Description'

                    mapping[tag_id] = (sku, description)

            except Exception as e:
                logger.warning(f"Error processing SKU row: {e}")
                continue

        self.update_mapping(mapping)

    def lookup(self, tag_id: str) -> Tuple[str, str]:
        """
        Look up SKU and description for a tag ID.

        Args:
            tag_id: RFID tag ID

        Returns:
            Tuple of (sku, description). Returns ('Unknown', tag_id) if not found.
        """
        with self._lock:
            if tag_id in self.sku_mapping:
                return self.sku_mapping[tag_id]
            else:
                logger.debug(f"Tag ID {tag_id} not found in SKU mapping")
                return ('Unknown', tag_id)

    def get_sku(self, tag_id: str) -> str:
        """
        Get SKU for a tag ID.

        Args:
            tag_id: RFID tag ID

        Returns:
            SKU code or 'Unknown'
        """
        sku, _ = self.lookup(tag_id)
        return sku

    def get_description(self, tag_id: str) -> str:
        """
        Get description for a tag ID.

        Args:
            tag_id: RFID tag ID

        Returns:
            Description or tag ID if not found
        """
        _, description = self.lookup(tag_id)
        return description

    def has_tag(self, tag_id: str) -> bool:
        """
        Check if tag ID exists in mapping.

        Args:
            tag_id: RFID tag ID

        Returns:
            True if tag is in mapping, False otherwise
        """
        with self._lock:
            return tag_id in self.sku_mapping

    def get_all_tags(self) -> list:
        """
        Get all tag IDs in mapping.

        Returns:
            List of tag IDs
        """
        with self._lock:
            return list(self.sku_mapping.keys())

    def get_mapping_count(self) -> int:
        """
        Get number of entries in mapping.

        Returns:
            Count of mapped tags
        """
        with self._lock:
            return len(self.sku_mapping)

    def save_cache(self) -> Dict:
        """
        Get mapping as dictionary for caching.

        Returns:
            Dictionary suitable for JSON serialization
        """
        with self._lock:
            return {
                tag_id: {'sku': sku, 'description': desc}
                for tag_id, (sku, desc) in self.sku_mapping.items()
            }

    def load_cache(self, cache_data: Dict):
        """
        Load mapping from cached data.

        Args:
            cache_data: Dictionary from save_cache()
        """
        mapping = {}
        for tag_id, data in cache_data.items():
            sku = data.get('sku', 'Unknown')
            description = data.get('description', tag_id)
            mapping[tag_id] = (sku, description)

        self.update_mapping(mapping)
        logger.info(f"Loaded SKU cache: {len(mapping)} entries")

    def add_tag(self, tag_id: str, sku: str, description: str):
        """
        Add or update a single tag mapping.

        Args:
            tag_id: RFID tag ID
            sku: SKU code
            description: Item description
        """
        with self._lock:
            self.sku_mapping[tag_id] = (sku, description)
        logger.debug(f"Added/updated tag: {tag_id} -> {sku}")

    def remove_tag(self, tag_id: str) -> bool:
        """
        Remove a tag from mapping.

        Args:
            tag_id: RFID tag ID

        Returns:
            True if tag was removed, False if not found
        """
        with self._lock:
            if tag_id in self.sku_mapping:
                del self.sku_mapping[tag_id]
                logger.debug(f"Removed tag: {tag_id}")
                return True
            return False

    def clear(self):
        """Clear all mappings."""
        with self._lock:
            count = len(self.sku_mapping)
            self.sku_mapping.clear()
        logger.info(f"Cleared SKU mapping ({count} entries)")
