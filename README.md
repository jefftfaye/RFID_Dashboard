# Quari RFID Autopair System

A production-ready RFID tracking system that automatically detects check-in/check-out events, syncs with Google Sheets, and provides real-time monitoring through an intuitive GUI. Designed for both **Raspberry Pi** and **Android** devices.

## Features

- **Automatic Check-in/Check-out**: Detects RFID tags and automatically checks out items after configurable timeout
- **Google Sheets Integration**: Real-time synchronization with cloud spreadsheet
- **Offline Operation**: Queues data when internet unavailable, syncs when reconnected
- **SKU Mapping**: Automatically maps Tag IDs to SKU codes and descriptions
- **Persistent State**: Tag memory survives app restarts
- **Auto-Reconnect**: Handles RFID reader and network disconnections gracefully
- **Multi-Platform**: Runs on Raspberry Pi and Android devices
- **Real-Time GUI**: Live display of active items with connection status indicators

## Platform Support

### Raspberry Pi
- **OS**: Raspberry Pi OS (Debian-based)
- **GUI**: Tkinter (lightweight, built-in)
- **Deployment**: Systemd service for auto-start
- **Use Case**: Permanent installation with HDMI display or touchscreen

### Android
- **OS**: Android 8.0+ (API 26+)
- **GUI**: Kivy (touch-optimized)
- **Deployment**: Standalone APK
- **Use Case**: Mobile monitoring and portable installations

## Quick Start

### Raspberry Pi Installation

```bash
# Clone repository
git clone <repository-url>
cd RFID_Dashboard

# Run installer
chmod +x install_pi.sh
./install_pi.sh

# Configure
nano ~/quari/config.json

# Add credentials
cp /path/to/credentials.json ~/quari/credentials.json

# Start service
sudo systemctl start quari-autopair
sudo systemctl enable quari-autopair
```

See [README_PI.md](README_PI.md) for detailed installation and configuration.

### Android Build

```bash
# Install Buildozer
pip install buildozer

# Build APK
chmod +x build_android.sh
./build_android.sh debug

# Install to device
./build_android.sh install
```

See [README_ANDROID.md](README_ANDROID.md) for detailed build and deployment instructions.

## Architecture

```
quari_autopair/
├── core/                   # Core functionality
│   ├── rfid_reader.py     # RFID communication
│   ├── data_sync.py       # Google Sheets sync
│   ├── sku_manager.py     # SKU lookup & cache
│   ├── tag_manager.py     # Check-in/out logic
│   └── storage.py         # Local file operations
├── gui/                   # User interfaces
│   ├── tkinter_gui.py     # Raspberry Pi GUI
│   └── kivy_gui.py        # Android GUI
└── utils/                 # Utilities
    ├── config.py          # Configuration management
    ├── logger.py          # Logging setup
    └── credentials.py     # Credential handling
```

## Configuration

Configuration is managed through `config.json`. Key settings:

```json
{
  "unit": {
    "name": "Quari 1",
    "number": "1"
  },
  "rfid_reader": {
    "ip": "192.168.1.133",
    "port": 2022
  },
  "google_sheets": {
    "spreadsheet_id": "YOUR_SPREADSHEET_ID",
    "data_sheet": "Sheet1",
    "sku_sheet": "SKUs"
  },
  "timeouts": {
    "checkout_seconds": 60,
    "sku_refresh_seconds": 300
  }
}
```

See `config.json.template` for all available options.

## Google Sheets Setup

### 1. Create Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select existing
3. Enable Google Sheets API
4. Create Service Account credentials
5. Download JSON key file

### 2. Prepare Spreadsheet

Create a Google Sheet with two sheets:

**Sheet1 (Data Log)**:
- Columns: Timestamp, Unit Name, Unit Number, Tag ID, Event Type, SKU, Description

**SKUs (Mapping)**:
- Columns: Tag ID, SKU, Description

### 3. Share Spreadsheet

Share your spreadsheet with the service account email (found in credentials.json)

## Hardware Requirements

### Raspberry Pi
- Raspberry Pi 3B+ or newer
- 8GB+ SD card
- HDMI display or touchscreen
- Network connection (Ethernet or WiFi)

### Android
- Android 8.0+ device
- Network connection (WiFi)
- ~50MB free storage

### RFID Reader
- CFID CF810 or compatible
- Network connection to same network as device
- Fixed IP address recommended

## Troubleshooting

### Connection Issues

**RFID Reader not connecting:**
- Verify IP address in config.json
- Check network connectivity
- Ensure reader is powered on
- Check firewall settings

**Google Sheets sync failing:**
- Verify credentials.json is present
- Check service account permissions
- Ensure spreadsheet is shared with service account
- Verify internet connectivity

### Raspberry Pi Service Issues

```bash
# Check service status
sudo systemctl status quari-autopair

# View logs
sudo journalctl -u quari-autopair -f

# Restart service
sudo systemctl restart quari-autopair
```

### Android Issues

```bash
# View app logs
adb logcat | grep python

# Reinstall app
adb uninstall com.quari.quariautopair
./build_android.sh install
```

## Development

### Running Locally

**Raspberry Pi:**
```bash
cd ~/quari
./venv/bin/python main_pi.py
```

**Android (Desktop Testing):**
```bash
python main_android.py
```

### Dependencies

Install development dependencies:
```bash
pip install -r requirements.txt          # Pi version
pip install -r requirements_android.txt  # Android version
```

## License

See [LICENSE](LICENSE) file for details.

## Support

For issues, questions, or contributions:
- Create an issue on GitHub
- See documentation in `docs/` folder
- Check troubleshooting section above

## Acknowledgments

- CFID CF810 RFID reader integration
- Google Sheets API
- Kivy framework for Android support
- Raspberry Pi community

---

**Version**: 1.0.0
**Last Updated**: November 2025
