# Quari RFID Autopair - Android Build & Deployment Guide

Complete guide for building and deploying the Quari RFID Autopair system on Android devices.

## Prerequisites

### Build Machine Requirements
- Linux (Ubuntu 20.04+ recommended) or macOS
- Python 3.7+
- Git
- 20GB+ free disk space
- Internet connection

### Android Device Requirements
- Android 8.0+ (API level 26+)
- ~50MB free storage
- WiFi connection to same network as RFID reader

## Build Environment Setup

### Install System Dependencies (Ubuntu/Debian)

```bash
sudo apt-get update
sudo apt-get install -y \
    git zip unzip openjdk-17-jdk python3-pip \
    autoconf libtool pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 \
    cmake libffi-dev libssl-dev
```

### Install Buildozer

```bash
pip install --upgrade pip
pip install buildozer
pip install cython
```

### Install Android Tools

Buildozer will automatically download Android SDK and NDK on first build, but you can pre-install:

```bash
# Optional: Install Android SDK manually
wget https://dl.google.com/android/repository/commandlinetools-linux-latest.zip
unzip commandlinetools-linux-latest.zip -d ~/android-sdk
```

## Building the APK

### Step 1: Clone Repository

```bash
git clone <repository-url> RFID_Dashboard
cd RFID_Dashboard
```

### Step 2: Configure Build

The `buildozer.spec` file is pre-configured, but you can customize:

```ini
# Edit package name
package.name = quariautopair

# Edit version
version = 1.0.0

# Edit permissions (already configured)
android.permissions = INTERNET,ACCESS_NETWORK_STATE,...
```

### Step 3: Build Debug APK

```bash
chmod +x build_android.sh
./build_android.sh debug
```

**First build takes 30-60 minutes** as it downloads and compiles dependencies.

Subsequent builds are much faster (~5 minutes).

### Step 4: Locate APK

After successful build:
```
bin/quariautopair-1.0.0-debug.apk
```

## Building Release APK

For production deployment:

```bash
./build_android.sh release
```

This creates an unsigned APK. To sign it:

### Create Keystore

```bash
keytool -genkey -v \
    -keystore quari-release-key.keystore \
    -alias quari-key \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000
```

### Sign APK

```bash
jarsigner -verbose \
    -sigalg SHA256withRSA \
    -digestalg SHA-256 \
    -keystore quari-release-key.keystore \
    bin/quariautopair-1.0.0-release-unsigned.apk \
    quari-key
```

### Align APK

```bash
zipalign -v 4 \
    bin/quariautopair-1.0.0-release-unsigned.apk \
    bin/quariautopair-1.0.0-release.apk
```

## Installation

### Install via ADB

```bash
# Enable USB debugging on Android device
# Connect device via USB

# Install APK
./build_android.sh install

# Or manually:
adb install -r bin/quariautopair-1.0.0-debug.apk
```

### Install via File Transfer

1. Copy APK to device
2. Open APK file on device
3. Allow installation from unknown sources
4. Install app

## Configuration

### First Run Setup

On first run, the app creates default configuration at:
```
/data/data/com.quari.quariautopair/files/config.json
```

### Modify Configuration

**Option 1: Rebuild with config**

1. Edit `config.json` in source directory
2. Rebuild APK with embedded config

**Option 2: Manual edit (requires root)**

```bash
adb shell
cd /data/data/com.quari.quariautopair/files
vi config.json
```

**Option 3: Create config UI** (Future enhancement)

### Add Credentials

**Embed in APK:**
1. Place `credentials.json` in source directory
2. Rebuild APK
3. App will copy to data directory on first run

**Manual installation:**
```bash
adb push credentials.json /sdcard/Download/
# Then copy via file manager or app logic
```

## Running and Debugging

### View Logs

```bash
# All app output
adb logcat | grep python

# Filtered logs
adb logcat -s python:D

# Save to file
adb logcat | grep python > app_log.txt
```

### Monitor Performance

```bash
# CPU and memory usage
adb shell top | grep quariautopair
```

### Clear App Data

```bash
adb shell pm clear com.quari.quariautopair
```

### Uninstall

```bash
adb uninstall com.quari.quariautopair
```

## Troubleshooting

### Build Issues

**Issue**: `buildozer android debug` fails

**Solutions**:

1. Clean build:
   ```bash
   buildozer android clean
   rm -rf .buildozer
   ./build_android.sh clean
   ```

2. Update Buildozer:
   ```bash
   pip install --upgrade buildozer
   ```

3. Check Java version:
   ```bash
   java -version
   # Should be 17 or compatible
   ```

4. Increase memory:
   ```bash
   export GRADLE_OPTS="-Xmx4096m"
   ```

### Installation Fails

**Issue**: "App not installed" error

**Solutions**:

1. Enable unknown sources in Android settings

2. Uninstall old version:
   ```bash
   adb uninstall com.quari.quariautopair
   ```

3. Check architecture compatibility:
   - Buildozer spec includes both arm64-v8a and armeabi-v7a
   - Older devices may need x86 build

### App Crashes on Startup

**Check logs:**
```bash
adb logcat -s python:E
```

**Common issues**:

1. Missing dependencies:
   - Check buildozer.spec requirements list
   - Rebuild with all dependencies

2. Permission denied:
   - Verify Android permissions in manifest
   - Check runtime permissions

3. Network access:
   - Ensure INTERNET permission granted
   - Check WiFi connection

### RFID Reader Not Connecting

**Issue**: Cannot connect to RFID reader

**Solutions**:

1. Verify device on same WiFi network
2. Check reader IP in config
3. Test connectivity:
   ```bash
   # On Android via Termux or similar
   ping 192.168.1.133
   ```

4. Check firewall settings on network

### Google Sheets Sync Failing

**Issue**: Cannot sync to Google Sheets

**Solutions**:

1. Verify credentials.json embedded in APK
2. Check internet connectivity
3. Verify service account permissions
4. Check logs for specific error

### App Running Slowly

**Solutions**:

1. Reduce GUI update interval in config
2. Close other apps
3. Clear app cache
4. Check for background sync issues

## Android-Specific Features

### Background Service

App continues running when minimized using WAKE_LOCK permission.

To stop background operation:
- Force stop app in Android settings
- Or implement proper background service (future enhancement)

### Storage

App data stored in:
```
/data/data/com.quari.quariautopair/files/
```

Data files:
- `config.json` - Configuration
- `credentials.json` - Google credentials
- `data/` - Application data
- `data/logs/` - Log files

### Permissions

Required permissions (auto-requested):
- `INTERNET` - Network communication
- `ACCESS_NETWORK_STATE` - Check connectivity
- `WRITE_EXTERNAL_STORAGE` - Data storage
- `READ_EXTERNAL_STORAGE` - Read configuration
- `WAKE_LOCK` - Keep running in background

## Advanced Build Options

### Build for Specific Architecture

Edit `buildozer.spec`:
```ini
# ARM 64-bit only
android.archs = arm64-v8a

# ARM 32-bit only
android.archs = armeabi-v7a

# x86 (emulator/tablets)
android.archs = x86_64
```

### Change Package Name

Edit `buildozer.spec`:
```ini
package.name = myappname
package.domain = com.mycompany
```

Then clean and rebuild:
```bash
./build_android.sh clean
```

### Add App Icon

1. Create `icon.png` (512x512)
2. Edit `buildozer.spec`:
   ```ini
   icon.filename = %(source.dir)s/icon.png
   ```
3. Rebuild

### Add Splash Screen

1. Create `presplash.png` (recommended 512x512)
2. Edit `buildozer.spec`:
   ```ini
   presplash.filename = %(source.dir)s/presplash.png
   ```
3. Rebuild

## Distribution

### Google Play Store

To publish on Play Store:

1. Build release APK (signed)
2. Create Play Store account
3. Prepare store listing:
   - App description
   - Screenshots
   - Privacy policy
4. Upload signed APK
5. Submit for review

### Direct Distribution

Share APK file directly:
1. Build release APK
2. Host on web server or cloud storage
3. Share download link
4. Users install via APK file

**Note**: Users must enable "Install from unknown sources"

## Performance Optimization

### Reduce APK Size

1. Remove unused dependencies from buildozer.spec
2. Use specific architectures only
3. Enable ProGuard (advanced)

### Improve Startup Time

1. Lazy load SKU data
2. Reduce initial sync operations
3. Cache more aggressively

### Battery Optimization

1. Increase update intervals
2. Use Android JobScheduler for background tasks
3. Reduce network polling frequency

## Testing

### Emulator Testing

```bash
# Install Android Studio
# Create AVD (Android Virtual Device)
# Build and install APK
adb -e install bin/quariautopair-1.0.0-debug.apk
```

**Note**: Network configuration in emulator may differ from physical device

### Physical Device Testing

Recommended for RFID reader connectivity testing.

## Continuous Integration

### Automated Builds

Example GitHub Actions workflow:

```yaml
name: Build Android APK
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      - name: Install Buildozer
        run: pip install buildozer
      - name: Build APK
        run: ./build_android.sh debug
      - name: Upload APK
        uses: actions/upload-artifact@v2
        with:
          name: app
          path: bin/*.apk
```

## Support

For Android-specific issues:
- Check ADB logs: `adb logcat | grep python`
- Verify buildozer version: `buildozer --version`
- Check Python version: `python --version`
- Review buildozer.spec configuration

Common resources:
- [Buildozer Documentation](https://buildozer.readthedocs.io/)
- [Kivy Android Documentation](https://kivy.org/doc/stable/guide/packaging-android.html)
- [Python for Android](https://python-for-android.readthedocs.io/)

---

**Platform**: Android 8.0+ (API 26+)
**Build Tool**: Buildozer 1.5+
**Framework**: Kivy 2.3+
