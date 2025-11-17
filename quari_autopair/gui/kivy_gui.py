"""Kivy GUI for Android and cross-platform deployment."""

import logging
from typing import List, Callable, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.gridlayout import GridLayout
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.utils import platform
    KIVY_AVAILABLE = True
except ImportError:
    KIVY_AVAILABLE = False
    logger.warning("Kivy not available - Android GUI will not work")


if KIVY_AVAILABLE:
    from ..core.tag_manager import ActiveTag

    class TagListItem(BoxLayout):
        """Widget for displaying a single tag."""

        def __init__(self, tag: ActiveTag, **kwargs):
            super().__init__(**kwargs)
            self.orientation = 'vertical'
            self.size_hint_y = None
            self.height = 120
            self.padding = [10, 5]
            self.spacing = 5

            # Calculate duration
            now = datetime.now()
            duration = now - tag.check_in_time
            duration_str = str(duration).split('.')[0]

            # Main info
            main_label = Label(
                text=f"[b]{tag.sku or 'Unknown'}[/b] - {tag.tag_id}",
                markup=True,
                size_hint_y=None,
                height=30,
                color=(0.1, 0.1, 0.1, 1)
            )
            self.add_widget(main_label)

            # Description
            desc_label = Label(
                text=tag.description or 'No Description',
                size_hint_y=None,
                height=30,
                color=(0.3, 0.3, 0.3, 1)
            )
            self.add_widget(desc_label)

            # Time info
            time_label = Label(
                text=f"Check-in: {tag.check_in_time.strftime('%H:%M:%S')} | Duration: {duration_str}",
                size_hint_y=None,
                height=30,
                color=(0.5, 0.5, 0.5, 1)
            )
            self.add_widget(time_label)

            # Separator
            separator = BoxLayout(size_hint_y=None, height=1)
            separator.canvas.before.clear()
            from kivy.graphics import Color, Rectangle
            with separator.canvas.before:
                Color(0.8, 0.8, 0.8, 1)
                self.rect = Rectangle(pos=separator.pos, size=separator.size)
            separator.bind(pos=self._update_rect, size=self._update_rect)
            self.add_widget(separator)

        def _update_rect(self, instance, value):
            self.rect.pos = instance.pos
            self.rect.size = instance.size


    class QuariKivyGUI(BoxLayout):
        """Main Kivy GUI layout."""

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.orientation = 'vertical'

            # Connection status
            self.rfid_connected = False
            self.sheets_connected = False

            # Callbacks
            self.on_update: Optional[Callable[[], List[ActiveTag]]] = None

            # Build UI
            self._build_ui()

        def _build_ui(self):
            """Build the user interface."""
            # Header
            header = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                height=140,
                padding=[10, 10]
            )
            header.canvas.before.clear()
            from kivy.graphics import Color, Rectangle
            with header.canvas.before:
                Color(0.17, 0.24, 0.31, 1)  # #2c3e50
                self.header_rect = Rectangle(pos=header.pos, size=header.size)
            header.bind(pos=self._update_header_rect, size=self._update_header_rect)

            # Title
            title = Label(
                text='[b]Quari RFID Autopair[/b]',
                markup=True,
                font_size='24sp',
                size_hint_y=None,
                height=50,
                color=(1, 1, 1, 1)
            )
            header.add_widget(title)

            # Status bar
            status_bar = BoxLayout(
                orientation='horizontal',
                size_hint_y=None,
                height=40,
                spacing=10
            )

            self.count_label = Label(
                text='Active: 0',
                size_hint_x=0.4,
                color=(1, 1, 1, 1)
            )
            status_bar.add_widget(self.count_label)

            self.rfid_status_label = Label(
                text='RFID: Disconnected',
                size_hint_x=0.3,
                color=(0.91, 0.3, 0.24, 1)  # Red
            )
            status_bar.add_widget(self.rfid_status_label)

            self.sheets_status_label = Label(
                text='Sheets: Disconnected',
                size_hint_x=0.3,
                color=(0.91, 0.3, 0.24, 1)  # Red
            )
            status_bar.add_widget(self.sheets_status_label)

            header.add_widget(status_bar)

            # Time label
            self.time_label = Label(
                text='',
                size_hint_y=None,
                height=30,
                color=(0.8, 0.8, 0.8, 1)
            )
            header.add_widget(self.time_label)

            self.add_widget(header)

            # Scrollable content area
            scroll = ScrollView(
                do_scroll_x=False,
                do_scroll_y=True
            )

            self.content_layout = GridLayout(
                cols=1,
                spacing=5,
                size_hint_y=None,
                padding=[10, 10]
            )
            self.content_layout.bind(minimum_height=self.content_layout.setter('height'))

            scroll.add_widget(self.content_layout)
            self.add_widget(scroll)

        def _update_header_rect(self, instance, value):
            self.header_rect.pos = instance.pos
            self.header_rect.size = instance.size

        def update_display(self, active_tags: List[ActiveTag]):
            """
            Update display with active tags.

            Args:
                active_tags: List of active tags
            """
            # Clear current content
            self.content_layout.clear_widgets()

            # Update count
            self.count_label.text = f'Active: {len(active_tags)}'

            # Update time
            now = datetime.now()
            self.time_label.text = now.strftime('%Y-%m-%d %H:%M:%S')

            # Add tag items
            if active_tags:
                for tag in active_tags:
                    item = TagListItem(tag)
                    self.content_layout.add_widget(item)
            else:
                # Show empty message
                empty_label = Label(
                    text='No active tags',
                    size_hint_y=None,
                    height=100,
                    color=(0.5, 0.5, 0.5, 1)
                )
                self.content_layout.add_widget(empty_label)

        def update_connection_status(self, rfid_connected: bool, sheets_connected: bool):
            """
            Update connection status.

            Args:
                rfid_connected: RFID connection status
                sheets_connected: Google Sheets connection status
            """
            self.rfid_connected = rfid_connected
            self.sheets_connected = sheets_connected

            # Update RFID status
            if rfid_connected:
                self.rfid_status_label.text = 'RFID: Connected'
                self.rfid_status_label.color = (0.15, 0.68, 0.38, 1)  # Green
            else:
                self.rfid_status_label.text = 'RFID: Disconnected'
                self.rfid_status_label.color = (0.91, 0.3, 0.24, 1)  # Red

            # Update Sheets status
            if sheets_connected:
                self.sheets_status_label.text = 'Sheets: Connected'
                self.sheets_status_label.color = (0.15, 0.68, 0.38, 1)  # Green
            else:
                self.sheets_status_label.text = 'Sheets: Disconnected'
                self.sheets_status_label.color = (0.91, 0.3, 0.24, 1)  # Red


    class QuariApp(App):
        """Main Kivy application."""

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.gui: Optional[QuariKivyGUI] = None
            self.update_interval = 1.0  # seconds
            self.update_event = None

            # Callbacks
            self.on_update: Optional[Callable[[], List[ActiveTag]]] = None
            self.on_close: Optional[Callable[[], None]] = None

        def build(self):
            """Build the application."""
            self.title = 'Quari RFID Autopair'

            # Set window size for desktop
            if platform not in ('android', 'ios'):
                Window.size = (800, 600)

            self.gui = QuariKivyGUI()
            self.gui.on_update = self.on_update

            # Start periodic updates
            self.update_event = Clock.schedule_interval(
                self._periodic_update,
                self.update_interval
            )

            return self.gui

        def _periodic_update(self, dt):
            """Periodic update callback."""
            try:
                if self.on_update:
                    active_tags = self.on_update()
                    if active_tags is not None and self.gui:
                        self.gui.update_display(active_tags)
            except Exception as e:
                logger.error(f"Error in periodic update: {e}")

        def update_connection_status(self, rfid_connected: bool, sheets_connected: bool):
            """
            Update connection status.

            Args:
                rfid_connected: RFID connection status
                sheets_connected: Google Sheets connection status
            """
            if self.gui:
                self.gui.update_connection_status(rfid_connected, sheets_connected)

        def on_stop(self):
            """Called when application is closing."""
            logger.info("Application stopping")

            # Cancel scheduled updates
            if self.update_event:
                self.update_event.cancel()

            # Call close callback
            if self.on_close:
                try:
                    self.on_close()
                except Exception as e:
                    logger.error(f"Error in close callback: {e}")

else:
    # Dummy classes when Kivy not available
    class QuariApp:
        """Dummy Kivy app when Kivy not available."""

        def __init__(self, **kwargs):
            raise ImportError(
                "Kivy is not installed. "
                "Install with: pip install kivy"
            )
