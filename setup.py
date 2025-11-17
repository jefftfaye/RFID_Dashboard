#!/usr/bin/env python3
"""
Jarvis AI Assistant - Initial Setup Script
"""
import sys
import subprocess
import os
from pathlib import Path


def main():
    """Run setup wizard"""
    print("=" * 60)
    print("🤖 Jarvis AI Assistant - Setup")
    print("=" * 60)
    print()

    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        sys.exit(1)

    print("✓ Python version OK")

    # Check if .env exists
    if Path(".env").exists():
        response = input("\n.env file exists. Run setup wizard anyway? (y/N): ")
        if response.lower() != 'y':
            print("\nSetup cancelled. To start Jarvis:")
            print("  python backend/main.py")
            return

    # Install dependencies
    print("\n📦 Installing Python dependencies...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True
        )
        print("✓ Dependencies installed")
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        sys.exit(1)

    # Run setup wizard
    print("\n🚀 Launching setup wizard...")
    from backend.setup_wizard import SetupWizard

    wizard = SetupWizard()
    wizard.run_interactive_setup()


if __name__ == "__main__":
    main()
