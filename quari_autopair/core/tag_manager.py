"""Tag management and check-in/check-out logic for RFID system."""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
import threading

logger = logging.getLogger(__name__)


@dataclass
class TagEvent:
    """Represents a tag check-in or check-out event."""
    tag_id: str
    event_type: str  # 'check_in' or 'check_out'
    timestamp: str
    sku: Optional[str] = None
    description: Optional[str] = None
    unit_name: Optional[str] = None
    unit_number: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class ActiveTag:
    """Represents an active tag currently checked in."""
    tag_id: str
    check_in_time: datetime
    last_seen: datetime
    sku: Optional[str] = None
    description: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            'tag_id': self.tag_id,
            'check_in_time': self.check_in_time.isoformat(),
            'last_seen': self.last_seen.isoformat(),
            'sku': self.sku,
            'description': self.description
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'ActiveTag':
        """Create from dictionary."""
        return cls(
            tag_id=data['tag_id'],
            check_in_time=datetime.fromisoformat(data['check_in_time']),
            last_seen=datetime.fromisoformat(data['last_seen']),
            sku=data.get('sku'),
            description=data.get('description')
        )


class TagManager:
    """Manages RFID tag check-in/check-out logic and state."""

    def __init__(
        self,
        checkout_timeout: int = 60,
        unit_name: str = "Quari 1",
        unit_number: str = "1"
    ):
        """
        Initialize tag manager.

        Args:
            checkout_timeout: Seconds before auto-checkout when tag not seen
            unit_name: Name of this unit
            unit_number: Number/ID of this unit
        """
        self.checkout_timeout = checkout_timeout
        self.unit_name = unit_name
        self.unit_number = unit_number

        self.active_tags: Dict[str, ActiveTag] = {}
        self._lock = threading.Lock()

        # Callbacks
        self.on_check_in: Optional[Callable[[TagEvent], None]] = None
        self.on_check_out: Optional[Callable[[TagEvent], None]] = None

        logger.info(f"TagManager initialized: timeout={checkout_timeout}s, unit={unit_name}")

    def process_tag(self, tag_id: str, sku: Optional[str] = None, description: Optional[str] = None) -> Optional[TagEvent]:
        """
        Process a detected RFID tag.

        Args:
            tag_id: RFID tag ID
            sku: Optional SKU code
            description: Optional item description

        Returns:
            TagEvent if state changed, None otherwise
        """
        now = datetime.now()

        with self._lock:
            if tag_id in self.active_tags:
                # Tag already active, update last seen time
                self.active_tags[tag_id].last_seen = now
                logger.debug(f"Tag {tag_id} updated last_seen")
                return None
            else:
                # New tag check-in
                active_tag = ActiveTag(
                    tag_id=tag_id,
                    check_in_time=now,
                    last_seen=now,
                    sku=sku,
                    description=description
                )
                self.active_tags[tag_id] = active_tag

                event = TagEvent(
                    tag_id=tag_id,
                    event_type='check_in',
                    timestamp=now.isoformat(),
                    sku=sku,
                    description=description,
                    unit_name=self.unit_name,
                    unit_number=self.unit_number
                )

                logger.info(f"Check-in: {tag_id} ({sku})")

                # Trigger callback
                if self.on_check_in:
                    try:
                        self.on_check_in(event)
                    except Exception as e:
                        logger.error(f"Error in check-in callback: {e}")

                return event

    def check_timeouts(self) -> List[TagEvent]:
        """
        Check for tags that haven't been seen and should be checked out.

        Returns:
            List of check-out events
        """
        now = datetime.now()
        timeout_threshold = now - timedelta(seconds=self.checkout_timeout)
        checkout_events = []

        with self._lock:
            timed_out_tags = [
                tag_id for tag_id, tag in self.active_tags.items()
                if tag.last_seen < timeout_threshold
            ]

            for tag_id in timed_out_tags:
                event = self._checkout_tag(tag_id, now)
                if event:
                    checkout_events.append(event)

        if checkout_events:
            logger.info(f"Auto-checkout: {len(checkout_events)} tags")

        return checkout_events

    def manual_checkout(self, tag_id: str) -> Optional[TagEvent]:
        """
        Manually checkout a tag.

        Args:
            tag_id: Tag ID to checkout

        Returns:
            TagEvent if successful, None otherwise
        """
        with self._lock:
            return self._checkout_tag(tag_id, datetime.now())

    def _checkout_tag(self, tag_id: str, timestamp: datetime) -> Optional[TagEvent]:
        """
        Internal method to checkout a tag (must be called with lock held).

        Args:
            tag_id: Tag ID to checkout
            timestamp: Checkout timestamp

        Returns:
            TagEvent if successful, None otherwise
        """
        if tag_id not in self.active_tags:
            return None

        active_tag = self.active_tags.pop(tag_id)

        event = TagEvent(
            tag_id=tag_id,
            event_type='check_out',
            timestamp=timestamp.isoformat(),
            sku=active_tag.sku,
            description=active_tag.description,
            unit_name=self.unit_name,
            unit_number=self.unit_number
        )

        logger.info(f"Check-out: {tag_id} ({active_tag.sku})")

        # Trigger callback
        if self.on_check_out:
            try:
                self.on_check_out(event)
            except Exception as e:
                logger.error(f"Error in check-out callback: {e}")

        return event

    def get_active_tags(self) -> List[ActiveTag]:
        """
        Get list of currently active tags.

        Returns:
            List of active tags
        """
        with self._lock:
            return list(self.active_tags.values())

    def get_active_count(self) -> int:
        """
        Get count of active tags.

        Returns:
            Number of active tags
        """
        with self._lock:
            return len(self.active_tags)

    def is_tag_active(self, tag_id: str) -> bool:
        """
        Check if a tag is currently active.

        Args:
            tag_id: Tag ID to check

        Returns:
            True if tag is active, False otherwise
        """
        with self._lock:
            return tag_id in self.active_tags

    def clear_all_tags(self) -> List[TagEvent]:
        """
        Checkout all active tags.

        Returns:
            List of checkout events
        """
        now = datetime.now()
        events = []

        with self._lock:
            for tag_id in list(self.active_tags.keys()):
                event = self._checkout_tag(tag_id, now)
                if event:
                    events.append(event)

        logger.info(f"Cleared all tags: {len(events)} checked out")
        return events

    def save_state(self) -> Dict:
        """
        Save current state for persistence.

        Returns:
            Dictionary containing state
        """
        with self._lock:
            return {
                'active_tags': {
                    tag_id: tag.to_dict()
                    for tag_id, tag in self.active_tags.items()
                }
            }

    def load_state(self, state: Dict):
        """
        Load saved state.

        Args:
            state: Dictionary containing saved state
        """
        with self._lock:
            if 'active_tags' in state:
                self.active_tags = {
                    tag_id: ActiveTag.from_dict(tag_data)
                    for tag_id, tag_data in state['active_tags'].items()
                }
                logger.info(f"Loaded state: {len(self.active_tags)} active tags")
