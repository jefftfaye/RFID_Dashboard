# Quari RFID Autopair - Raspberry Pi Installation Guide

Complete guide for installing and deploying the Quari RFID Autopair system on Raspberry Pi.

## Prerequisites

### Hardware
- Raspberry Pi 3B+ or newer (4B recommended)
- 8GB+ microSD card with Raspberry Pi OS
- HDMI display or official touchscreen
- Network connection (Ethernet or WiFi)
- CFID CF810 RFID reader on same network

### Software
- Raspberry Pi OS (Bullseye or newer)
- Python 3.7 or higher
- Internet connection for initial setup

## Installation

### Step 1: Clone Repository

```bash
cd ~
git clone <repository-url> RFID_Dashboard
cd RFID_Dashboard
```

### Step 2: Run Installer

The installer script automates the entire installation process:

```bash
chmod +x install_pi.sh
./install_pi.sh
```

The installer will:
1. Check system requirements
2. Install system dependencies
3. Create installation directory (`~/quari`)
4. Create Python virtual environment
5. Install Python dependencies
6. Create systemd service
7. Setup directory structure

### Step 3: Configure Application

Edit the configuration file:

```bash
nano ~/quari/config.json
```

**Required settings:**
- `rfid_reader.ip` - IP address of your RFID reader
- `google_sheets.spreadsheet_id` - Your Google Sheets ID
- `unit.name` and `unit.number` - Identifier for this unit

**Example configuration:**
```json
{
  "unit": {
    "name": "Quari Unit 1",
    "number": "1"
  },
  "rfid_reader": {
    "ip": "192.168.1.133",
    "port": 2022
  },
  "google_sheets": {
    "spreadsheet_id": "1AbC...XyZ",
    "data_sheet": "Sheet1",
    "sku_sheet": "SKUs"
  }
}
```

### Step 4: Add Google Credentials

Copy your Google service account credentials:

```bash
cp /path/to/your/credentials.json ~/quari/credentials.json
```

**How to get credentials:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create project or select existing
3. Enable Google Sheets API
4. Create Service Account
5. Generate and download JSON key
6. Share your Google Sheet with the service account email

### Step 5: Test Installation

Test the application before enabling the service:

```bash
cd ~/quari
./venv/bin/python main_pi.py
```

Press `Ctrl+C` to stop.

If you see the GUI and no errors, the installation is successful!

### Step 6: Enable Service

Enable the systemd service for auto-start on boot:

```bash
sudo systemctl enable quari-autopair
sudo systemctl start quari-autopair
```

## Managing the Service

### View Status
```bash
sudo systemctl status quari-autopair
```

### Start/Stop/Restart
```bash
sudo systemctl start quari-autopair
sudo systemctl stop quari-autopair
sudo systemctl restart quari-autopair
```

### View Logs
```bash
# Real-time logs
sudo journalctl -u quari-autopair -f

# Last 100 lines
sudo journalctl -u quari-autopair -n 100

# Application log file
tail -f ~/quari/data/logs/quari_autopair.log
```

### Disable Auto-start
```bash
sudo systemctl disable quari-autopair
```

## Configuration Options

### Display Settings

**Fullscreen mode:**
```json
{
  "gui": {
    "fullscreen": true
  }
}
```

**Update interval (milliseconds):**
```json
{
  "gui": {
    "update_interval_ms": 1000
  }
}
```

### Timeout Settings

**Auto-checkout timeout (seconds):**
```json
{
  "timeouts": {
    "checkout_seconds": 60
  }
}
```

**SKU refresh interval (seconds):**
```json
{
  "timeouts": {
    "sku_refresh_seconds": 300
  }
}
```

### Data Storage

By default, data is stored in `~/quari/data/`. To change:

```json
{
  "storage": {
    "data_directory": "/custom/path/to/data"
  }
}
```

## Updating

### Update Code

```bash
cd ~/RFID_Dashboard
git pull origin main

# Reinstall
./install_pi.sh

# Restart service
sudo systemctl restart quari-autopair
```

### Update Dependencies

```bash
cd ~/quari
source venv/bin/activate
pip install --upgrade -r requirements.txt
deactivate

sudo systemctl restart quari-autopair
```

## Troubleshooting

### GUI Not Displaying

**Issue**: Service starts but no GUI appears

**Solution**:
1. Check if X11 is running:
   ```bash
   echo $DISPLAY
   ```
   Should show `:0` or similar

2. Grant X11 access:
   ```bash
   xhost +local:
   ```

3. Edit service file to include your username:
   ```bash
   sudo nano /etc/systemd/system/quari-autopair.service
   ```
   Change `User=pi` to your username

### RFID Reader Not Connecting

**Issue**: "RFID: Disconnected" in status bar

**Solutions**:
1. Verify reader IP:
   ```bash
   ping 192.168.1.133
   ```

2. Test socket connection:
   ```bash
   telnet 192.168.1.133 2022
   ```

3. Check config.json has correct IP and port

4. Ensure reader and Pi are on same network

### Google Sheets Not Syncing

**Issue**: "Sheets: Disconnected" or sync errors

**Solutions**:
1. Verify credentials file exists:
   ```bash
   ls -l ~/quari/credentials.json
   ```

2. Check service account has access to spreadsheet

3. Verify spreadsheet ID in config.json

4. Test internet connection:
   ```bash
   ping google.com
   ```

### Service Fails to Start

**Check logs:**
```bash
sudo journalctl -u quari-autopair -n 50
```

**Common issues:**
- Python dependency missing: Reinstall with `install_pi.sh`
- Config file invalid: Validate JSON syntax
- Credentials missing: Add credentials.json
- Permission issues: Check file ownership

### High CPU Usage

**Issue**: Application using too much CPU

**Solutions**:
1. Increase update interval in config:
   ```json
   {
     "gui": {
       "update_interval_ms": 2000
     }
   }
   ```

2. Check for network connectivity issues causing retries

### Permission Denied Errors

**Fix file ownership:**
```bash
sudo chown -R $USER:$USER ~/quari
```

## Network Setup

### Static IP for RFID Reader

Recommended to assign static IP to RFID reader via DHCP reservation:

1. Find reader MAC address
2. Configure router DHCP reservation
3. Update config.json with static IP

### Port Forwarding

If reader is on different subnet:
- Configure router port forwarding
- Update config.json with external IP/port

## Auto-start on Boot

The systemd service is configured to start automatically. To verify:

```bash
sudo systemctl is-enabled quari-autopair
```

Should return: `enabled`

If not:
```bash
sudo systemctl enable quari-autopair
```

## Backup and Restore

### Backup Configuration
```bash
# Backup directory
tar -czf quari-backup-$(date +%Y%m%d).tar.gz ~/quari/config.json ~/quari/credentials.json

# Backup to USB
cp ~/quari/config.json /media/usb/
cp ~/quari/credentials.json /media/usb/
```

### Restore Configuration
```bash
cp /media/usb/config.json ~/quari/
cp /media/usb/credentials.json ~/quari/
sudo systemctl restart quari-autopair
```

## Performance Optimization

### Reduce Memory Usage

Edit `/etc/systemd/system/quari-autopair.service`:
```ini
[Service]
Environment="PYTHONOPTIMIZE=2"
```

### Run Headless (No GUI)

For server deployments, modify main_pi.py to disable GUI and only log data.

## Uninstallation

```bash
# Stop and disable service
sudo systemctl stop quari-autopair
sudo systemctl disable quari-autopair

# Remove service file
sudo rm /etc/systemd/system/quari-autopair.service
sudo systemctl daemon-reload

# Remove installation
rm -rf ~/quari

# Remove source
rm -rf ~/RFID_Dashboard
```

## Advanced Configuration

### Run on Different Display

Edit service file:
```ini
Environment="DISPLAY=:1"
```

### Change User

Edit service file:
```ini
User=yourusername
WorkingDirectory=/home/yourusername/quari
```

## Support

For issues specific to Raspberry Pi deployment:
- Check systemd logs: `journalctl -u quari-autopair`
- Check application logs: `~/quari/data/logs/quari_autopair.log`
- Verify Python version: `python3 --version`
- Check dependencies: `pip list`

---

**Platform**: Raspberry Pi 3B+, 4B, 5
**OS**: Raspberry Pi OS (Bullseye or newer)
**Python**: 3.7+
