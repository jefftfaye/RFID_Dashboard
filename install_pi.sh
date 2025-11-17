#!/bin/bash
# Quari RFID Autopair - Raspberry Pi Installer
# This script installs and configures the Quari RFID Autopair system on Raspberry Pi

set -e  # Exit on error

echo "======================================"
echo "Quari RFID Autopair - Pi Installer"
echo "======================================"
echo ""

# Configuration
INSTALL_DIR="$HOME/quari"
VENV_DIR="$INSTALL_DIR/venv"
SERVICE_NAME="quari-autopair"
CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

# Check if running on Raspberry Pi
check_platform() {
    echo "Checking platform..."

    if [[ ! -f /proc/device-tree/model ]] || ! grep -q "Raspberry Pi" /proc/device-tree/model 2>/dev/null; then
        print_warning "This doesn't appear to be a Raspberry Pi"
        read -p "Continue anyway? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        print_status "Raspberry Pi detected"
    fi
}

# Check Python version
check_python() {
    echo "Checking Python version..."

    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi

    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

    if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 7 ]); then
        print_error "Python 3.7 or higher is required (found $PYTHON_VERSION)"
        exit 1
    fi

    print_status "Python $PYTHON_VERSION found"
}

# Install system dependencies
install_system_deps() {
    echo "Installing system dependencies..."

    sudo apt-get update
    sudo apt-get install -y \
        python3-pip \
        python3-venv \
        python3-tk \
        git \
        || { print_error "Failed to install system dependencies"; exit 1; }

    print_status "System dependencies installed"
}

# Create installation directory
create_install_dir() {
    echo "Creating installation directory..."

    if [ -d "$INSTALL_DIR" ]; then
        print_warning "Installation directory already exists"
        read -p "Remove existing installation? (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$INSTALL_DIR"
            print_status "Removed existing installation"
        else
            print_error "Installation cancelled"
            exit 1
        fi
    fi

    mkdir -p "$INSTALL_DIR"
    print_status "Created $INSTALL_DIR"
}

# Copy application files
copy_files() {
    echo "Copying application files..."

    # Copy main files
    cp -r "$CURRENT_DIR/quari_autopair" "$INSTALL_DIR/"
    cp "$CURRENT_DIR/main_pi.py" "$INSTALL_DIR/"
    cp "$CURRENT_DIR/requirements.txt" "$INSTALL_DIR/"
    cp "$CURRENT_DIR/config.json.template" "$INSTALL_DIR/"

    # Make main script executable
    chmod +x "$INSTALL_DIR/main_pi.py"

    print_status "Application files copied"
}

# Create virtual environment
create_venv() {
    echo "Creating virtual environment..."

    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"

    print_status "Virtual environment created"
}

# Install Python dependencies
install_python_deps() {
    echo "Installing Python dependencies..."

    source "$VENV_DIR/bin/activate"

    pip install --upgrade pip
    pip install -r "$INSTALL_DIR/requirements.txt"

    print_status "Python dependencies installed"
}

# Setup configuration
setup_config() {
    echo "Setting up configuration..."

    if [ -f "$INSTALL_DIR/config.json" ]; then
        print_warning "config.json already exists, skipping"
    else
        cp "$INSTALL_DIR/config.json.template" "$INSTALL_DIR/config.json"
        print_status "Created config.json from template"
        print_warning "IMPORTANT: Edit $INSTALL_DIR/config.json with your settings!"
    fi
}

# Setup credentials
setup_credentials() {
    echo "Setting up Google credentials..."

    if [ -f "$INSTALL_DIR/credentials.json" ]; then
        print_status "credentials.json found"
    else
        print_warning "credentials.json not found"
        echo "Please place your Google service account credentials at:"
        echo "  $INSTALL_DIR/credentials.json"
    fi
}

# Create systemd service
create_service() {
    echo "Creating systemd service..."

    SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=Quari RFID Autopair System
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$INSTALL_DIR
Environment="DISPLAY=:0"
Environment="XAUTHORITY=$HOME/.Xauthority"
ExecStart=$VENV_DIR/bin/python $INSTALL_DIR/main_pi.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    print_status "Systemd service created"
}

# Create data directories
create_data_dirs() {
    echo "Creating data directories..."

    mkdir -p "$INSTALL_DIR/data"
    mkdir -p "$INSTALL_DIR/data/logs"
    mkdir -p "$INSTALL_DIR/data/backups"

    print_status "Data directories created"
}

# Final instructions
print_instructions() {
    echo ""
    echo "======================================"
    echo "Installation Complete!"
    echo "======================================"
    echo ""
    echo "Next steps:"
    echo ""
    echo "1. Configure the application:"
    echo "   nano $INSTALL_DIR/config.json"
    echo ""
    echo "2. Add your Google service account credentials:"
    echo "   cp /path/to/credentials.json $INSTALL_DIR/credentials.json"
    echo ""
    echo "3. Test the application:"
    echo "   cd $INSTALL_DIR"
    echo "   $VENV_DIR/bin/python main_pi.py"
    echo ""
    echo "4. Enable and start the service:"
    echo "   sudo systemctl enable $SERVICE_NAME"
    echo "   sudo systemctl start $SERVICE_NAME"
    echo ""
    echo "5. View logs:"
    echo "   sudo journalctl -u $SERVICE_NAME -f"
    echo ""
    echo "6. Check status:"
    echo "   sudo systemctl status $SERVICE_NAME"
    echo ""
    echo "======================================"
}

# Main installation flow
main() {
    check_platform
    check_python
    install_system_deps
    create_install_dir
    copy_files
    create_venv
    install_python_deps
    create_data_dirs
    setup_config
    setup_credentials
    create_service
    print_instructions
}

# Run installation
main
