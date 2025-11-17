#!/bin/bash
# Quari RFID Autopair - Android Build Script
# This script builds the Android APK using Buildozer

set -e  # Exit on error

echo "======================================"
echo "Quari RFID Autopair - Android Builder"
echo "======================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

# Check if buildozer is installed
check_buildozer() {
    echo "Checking for Buildozer..."

    if ! command -v buildozer &> /dev/null; then
        print_error "Buildozer is not installed"
        echo ""
        echo "Install Buildozer with:"
        echo "  pip install buildozer"
        echo ""
        echo "You may also need to install Android build dependencies:"
        echo "  sudo apt-get install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev"
        echo ""
        exit 1
    fi

    print_status "Buildozer found"
}

# Check for required files
check_files() {
    echo "Checking required files..."

    if [ ! -f "buildozer.spec" ]; then
        print_error "buildozer.spec not found"
        exit 1
    fi

    if [ ! -f "main_android.py" ]; then
        print_error "main_android.py not found"
        exit 1
    fi

    # Rename main_android.py to main.py for Buildozer
    if [ -f "main.py" ]; then
        print_warning "main.py already exists"
    else
        cp main_android.py main.py
        print_status "Created main.py from main_android.py"
    fi

    print_status "Required files present"
}

# Create necessary directories
create_dirs() {
    echo "Creating build directories..."

    mkdir -p .buildozer
    mkdir -p bin

    print_status "Build directories created"
}

# Check credentials
check_credentials() {
    echo "Checking credentials..."

    if [ ! -f "credentials.json" ]; then
        print_warning "credentials.json not found"
        echo "You will need to add credentials.json to the app before it can connect to Google Sheets"
        echo "Consider embedding it in the APK or providing a setup wizard"
    else
        print_status "credentials.json found"
    fi
}

# Clean previous build
clean_build() {
    if [ "$1" = "clean" ]; then
        echo "Cleaning previous build..."
        buildozer android clean
        print_status "Build cleaned"
    fi
}

# Build debug APK
build_debug() {
    echo ""
    echo "Building debug APK..."
    echo "This may take a while on first run..."
    echo ""

    buildozer android debug

    print_status "Debug APK built successfully"

    # Find and display APK location
    APK_FILE=$(find bin -name "*.apk" | head -n 1)
    if [ -n "$APK_FILE" ]; then
        echo ""
        echo "APK Location: $APK_FILE"
        echo ""
    fi
}

# Build release APK
build_release() {
    echo ""
    echo "Building release APK..."
    echo "This may take a while..."
    echo ""

    buildozer android release

    print_status "Release APK built successfully"

    # Find and display APK location
    APK_FILE=$(find bin -name "*-release-unsigned.apk" | head -n 1)
    if [ -n "$APK_FILE" ]; then
        echo ""
        echo "Release APK Location: $APK_FILE"
        echo ""
        echo "NOTE: This APK is unsigned. To sign it:"
        echo "1. Create a keystore:"
        echo "   keytool -genkey -v -keystore my-release-key.keystore -alias my-key-alias -keyalg RSA -keysize 2048 -validity 10000"
        echo ""
        echo "2. Sign the APK:"
        echo "   jarsigner -verbose -sigalg SHA1withRSA -digestalg SHA1 -keystore my-release-key.keystore $APK_FILE my-key-alias"
        echo ""
        echo "3. Align the APK:"
        echo "   zipalign -v 4 $APK_FILE quari-autopair-aligned.apk"
        echo ""
    fi
}

# Install to device
install_device() {
    echo "Installing to Android device..."

    if ! command -v adb &> /dev/null; then
        print_error "adb is not installed"
        echo "Install Android SDK Platform Tools"
        exit 1
    fi

    APK_FILE=$(find bin -name "*.apk" | grep -v "unsigned" | head -n 1)

    if [ -z "$APK_FILE" ]; then
        print_error "No APK file found. Build first."
        exit 1
    fi

    adb install -r "$APK_FILE"

    print_status "Installed to device"
}

# Show usage
show_usage() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  debug     - Build debug APK (default)"
    echo "  release   - Build release APK"
    echo "  clean     - Clean build and rebuild debug"
    echo "  install   - Install APK to connected device"
    echo ""
}

# Main script
main() {
    COMMAND="${1:-debug}"

    case $COMMAND in
        debug)
            check_buildozer
            check_files
            create_dirs
            check_credentials
            build_debug
            ;;
        release)
            check_buildozer
            check_files
            create_dirs
            check_credentials
            build_release
            ;;
        clean)
            check_buildozer
            clean_build clean
            check_files
            create_dirs
            build_debug
            ;;
        install)
            install_device
            ;;
        help|--help|-h)
            show_usage
            ;;
        *)
            print_error "Unknown command: $COMMAND"
            show_usage
            exit 1
            ;;
    esac

    echo ""
    echo "======================================"
    echo "Build Complete!"
    echo "======================================"
}

main "$@"
