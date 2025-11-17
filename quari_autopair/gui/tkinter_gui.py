"""Tkinter GUI for Raspberry Pi deployment."""

import tkinter as tk
from tkinter import ttk
import logging
from typing import List, Callable, Optional
from datetime import datetime
from ..core.tag_manager import ActiveTag

logger = logging.getLogger(__name__)


class QuariTkinterGUI:
    """Tkinter-based GUI for Raspberry Pi."""

    def __init__(
        self,
        window_title: str = "Quari RFID Autopair",
        update_interval: int = 1000,
        fullscreen: bool = False,
        max_display_items: int = 20
    ):
        """
        Initialize Tkinter GUI.

        Args:
            window_title: Window title
            update_interval: Update interval in milliseconds
            fullscreen: Start in fullscreen mode
            max_display_items: Maximum items to display in list
        """
        self.window_title = window_title
        self.update_interval = update_interval
        self.fullscreen = fullscreen
        self.max_display_items = max_display_items

        self.root: Optional[tk.Tk] = None
        self.running = False

        # Callbacks
        self.on_update: Optional[Callable[[], List[ActiveTag]]] = None
        self.on_close: Optional[Callable[[], None]] = None

        # UI elements
        self.status_label: Optional[tk.Label] = None
        self.count_label: Optional[tk.Label] = None
        self.connection_label: Optional[tk.Label] = None
        self.tree: Optional[ttk.Treeview] = None

        # Connection status
        self.rfid_connected = False
        self.sheets_connected = False

    def setup(self):
        """Setup the GUI window and widgets."""
        self.root = tk.Tk()
        self.root.title(self.window_title)

        if self.fullscreen:
            self.root.attributes('-fullscreen', True)
            # Bind escape key to exit fullscreen
            self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False))
        else:
            self.root.geometry("1024x768")

        # Configure grid
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Header frame
        header_frame = tk.Frame(self.root, bg='#2c3e50', pady=10)
        header_frame.grid(row=0, column=0, sticky='ew')

        # Title
        title_label = tk.Label(
            header_frame,
            text=self.window_title,
            font=('Arial', 24, 'bold'),
            bg='#2c3e50',
            fg='white'
        )
        title_label.pack()

        # Status frame
        status_frame = tk.Frame(self.root, bg='#ecf0f1', pady=10)
        status_frame.grid(row=2, column=0, sticky='ew')

        # Count label
        self.count_label = tk.Label(
            status_frame,
            text="Active Tags: 0",
            font=('Arial', 16, 'bold'),
            bg='#ecf0f1',
            fg='#2c3e50'
        )
        self.count_label.pack(side=tk.LEFT, padx=20)

        # Connection status labels
        connection_frame = tk.Frame(status_frame, bg='#ecf0f1')
        connection_frame.pack(side=tk.RIGHT, padx=20)

        self.rfid_status_label = tk.Label(
            connection_frame,
            text="RFID: Disconnected",
            font=('Arial', 12),
            bg='#ecf0f1',
            fg='#e74c3c'
        )
        self.rfid_status_label.pack(side=tk.LEFT, padx=10)

        self.sheets_status_label = tk.Label(
            connection_frame,
            text="Sheets: Disconnected",
            font=('Arial', 12),
            bg='#ecf0f1',
            fg='#e74c3c'
        )
        self.sheets_status_label.pack(side=tk.LEFT, padx=10)

        # Current time label
        self.time_label = tk.Label(
            status_frame,
            text="",
            font=('Arial', 12),
            bg='#ecf0f1',
            fg='#2c3e50'
        )
        self.time_label.pack(side=tk.RIGHT, padx=20)

        # Main content frame
        content_frame = tk.Frame(self.root)
        content_frame.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)

        # Create treeview for active tags
        self._create_treeview(content_frame)

        logger.info("Tkinter GUI setup complete")

    def _create_treeview(self, parent):
        """Create treeview widget for displaying active tags."""
        # Scrollbar
        scrollbar = ttk.Scrollbar(parent)
        scrollbar.grid(row=0, column=1, sticky='ns')

        # Treeview
        self.tree = ttk.Treeview(
            parent,
            columns=('Tag ID', 'SKU', 'Description', 'Check-in Time', 'Duration'),
            show='headings',
            yscrollcommand=scrollbar.set
        )
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar.config(command=self.tree.yview)

        # Define columns
        self.tree.heading('Tag ID', text='Tag ID')
        self.tree.heading('SKU', text='SKU')
        self.tree.heading('Description', text='Description')
        self.tree.heading('Check-in Time', text='Check-in Time')
        self.tree.heading('Duration', text='Duration')

        # Column widths
        self.tree.column('Tag ID', width=150)
        self.tree.column('SKU', width=100)
        self.tree.column('Description', width=300)
        self.tree.column('Check-in Time', width=200)
        self.tree.column('Duration', width=100)

        # Style
        style = ttk.Style()
        style.configure('Treeview', rowheight=30, font=('Arial', 11))
        style.configure('Treeview.Heading', font=('Arial', 12, 'bold'))

    def update_display(self, active_tags: List[ActiveTag]):
        """
        Update the display with current active tags.

        Args:
            active_tags: List of active tags to display
        """
        if not self.root or not self.tree:
            return

        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Add active tags
        now = datetime.now()
        for tag in active_tags[:self.max_display_items]:
            duration = now - tag.check_in_time
            duration_str = str(duration).split('.')[0]  # Remove microseconds

            self.tree.insert('', 'end', values=(
                tag.tag_id,
                tag.sku or 'Unknown',
                tag.description or 'No Description',
                tag.check_in_time.strftime('%Y-%m-%d %H:%M:%S'),
                duration_str
            ))

        # Update count
        self.count_label.config(text=f"Active Tags: {len(active_tags)}")

        # Update time
        self.time_label.config(text=now.strftime('%Y-%m-%d %H:%M:%S'))

    def update_connection_status(self, rfid_connected: bool, sheets_connected: bool):
        """
        Update connection status indicators.

        Args:
            rfid_connected: RFID reader connection status
            sheets_connected: Google Sheets connection status
        """
        if not self.root:
            return

        self.rfid_connected = rfid_connected
        self.sheets_connected = sheets_connected

        # Update RFID status
        if rfid_connected:
            self.rfid_status_label.config(text="RFID: Connected", fg='#27ae60')
        else:
            self.rfid_status_label.config(text="RFID: Disconnected", fg='#e74c3c')

        # Update Sheets status
        if sheets_connected:
            self.sheets_status_label.config(text="Sheets: Connected", fg='#27ae60')
        else:
            self.sheets_status_label.config(text="Sheets: Disconnected", fg='#e74c3c')

    def _periodic_update(self):
        """Periodic update callback."""
        if not self.running:
            return

        try:
            # Call update callback to get active tags
            if self.on_update:
                active_tags = self.on_update()
                if active_tags is not None:
                    self.update_display(active_tags)

        except Exception as e:
            logger.error(f"Error in periodic update: {e}")

        # Schedule next update
        if self.root and self.running:
            self.root.after(self.update_interval, self._periodic_update)

    def run(self):
        """Run the GUI main loop."""
        if not self.root:
            self.setup()

        self.running = True

        # Start periodic updates
        self.root.after(self.update_interval, self._periodic_update)

        # Set close handler
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)

        logger.info("Starting Tkinter GUI main loop")
        self.root.mainloop()

    def _on_window_close(self):
        """Handle window close event."""
        logger.info("Window close requested")
        self.stop()

        if self.on_close:
            try:
                self.on_close()
            except Exception as e:
                logger.error(f"Error in close callback: {e}")

        if self.root:
            self.root.destroy()

    def stop(self):
        """Stop the GUI."""
        self.running = False
        logger.info("GUI stopped")

    def show_message(self, title: str, message: str):
        """
        Show a message dialog.

        Args:
            title: Dialog title
            message: Dialog message
        """
        if self.root:
            from tkinter import messagebox
            messagebox.showinfo(title, message)

    def show_error(self, title: str, message: str):
        """
        Show an error dialog.

        Args:
            title: Dialog title
            message: Error message
        """
        if self.root:
            from tkinter import messagebox
            messagebox.showerror(title, message)
