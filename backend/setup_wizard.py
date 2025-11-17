"""
Setup Wizard - Interactive configuration for first-time setup
"""
import os
from pathlib import Path
from typing import Dict, Optional, Any
from cryptography.fernet import Fernet
from backend.utils.logger import logger


class SetupWizard:
    """Interactive setup wizard for Jarvis configuration"""

    def __init__(self):
        self.env_path = Path(".env")
        self.env_example_path = Path(".env.example")
        self.config: Dict[str, str] = {}

    def run_interactive_setup(self):
        """Run interactive CLI setup (for terminal use)"""
        print("\n" + "="*60)
        print("🤖 Welcome to Jarvis AI Assistant Setup Wizard")
        print("="*60 + "\n")

        # Check if already configured
        if self.env_path.exists():
            response = input("Configuration file already exists. Overwrite? (y/N): ")
            if response.lower() != 'y':
                print("Setup cancelled.")
                return

        # Step 1: AI Provider
        print("\n📚 Step 1: AI Configuration")
        print("-" * 40)
        self._setup_ai_provider()

        # Step 2: Email
        print("\n📧 Step 2: Email Configuration")
        print("-" * 40)
        self._setup_email()

        # Step 3: Google Tasks (optional)
        print("\n✅ Step 3: Google Tasks (Optional)")
        print("-" * 40)
        self._setup_google_tasks()

        # Step 4: Whoop (optional)
        print("\n💪 Step 4: Whoop Integration (Optional)")
        print("-" * 40)
        self._setup_whoop()

        # Step 5: Communication (optional)
        print("\n💬 Step 5: Communication Platforms (Optional)")
        print("-" * 40)
        self._setup_communication()

        # Generate and save configuration
        print("\n💾 Saving configuration...")
        self._save_configuration()

        print("\n" + "="*60)
        print("✅ Setup Complete!")
        print("="*60)
        print("\nTo start Jarvis, run:")
        print("  python backend/main.py")
        print("\nOr with uvicorn:")
        print("  uvicorn backend.main:app --reload")
        print()

    def _setup_ai_provider(self):
        """Configure AI provider"""
        print("\nChoose your AI provider:")
        print("  1. Anthropic Claude (Recommended)")
        print("  2. OpenAI GPT-4")

        while True:
            choice = input("\nEnter choice (1 or 2): ").strip()
            if choice == "1":
                self.config["AI_PROVIDER"] = "anthropic"
                api_key = input("Enter your Anthropic API key: ").strip()
                if api_key:
                    self.config["ANTHROPIC_API_KEY"] = api_key
                    self.config["AI_MODEL"] = "claude-3-5-sonnet-20241022"
                    print("✓ Anthropic configured")
                    break
            elif choice == "2":
                self.config["AI_PROVIDER"] = "openai"
                api_key = input("Enter your OpenAI API key: ").strip()
                if api_key:
                    self.config["OPENAI_API_KEY"] = api_key
                    self.config["AI_MODEL"] = "gpt-4-turbo"
                    print("✓ OpenAI configured")
                    break
            print("Invalid choice. Please enter 1 or 2.")

    def _setup_email(self):
        """Configure email sources"""
        print("\nWhich email accounts do you want to connect?")
        print("  1. Gmail (Personal/Business)")
        print("  2. Outlook/Microsoft 365 (Corporate)")
        print("  3. Both")
        print("  4. Skip (configure later)")

        choice = input("\nEnter choice (1-4): ").strip()

        if choice in ["1", "3"]:
            self._setup_gmail()

        if choice in ["2", "3"]:
            self._setup_outlook()

        # Suggest fallback methods for corporate email
        if choice == "2":
            print("\n⚠️  Corporate Email Fallback Options:")
            print("If OAuth doesn't work, you can:")
            print("  1. Set up auto-forwarding rules to Gmail")
            print("  2. Use calendar ICS feed for meeting invites")
            print("  3. Use browser extension (coming soon)")
            print("\nThese will be configured in the dashboard.")

    def _setup_gmail(self):
        """Configure Gmail"""
        print("\n📧 Gmail Setup")
        print("To use Gmail, you need OAuth credentials from Google Cloud Console.")
        print("Follow: https://developers.google.com/gmail/api/quickstart/python")

        setup = input("\nDo you have Gmail OAuth credentials? (y/N): ").strip().lower()

        if setup == 'y':
            client_id = input("Client ID: ").strip()
            client_secret = input("Client Secret: ").strip()

            if client_id and client_secret:
                self.config["GMAIL_ENABLED"] = "true"
                self.config["GMAIL_CLIENT_ID"] = client_id
                self.config["GMAIL_CLIENT_SECRET"] = client_secret
                print("✓ Gmail configured (OAuth flow will run on first start)")
        else:
            print("Skipping Gmail. You can configure this later in .env file.")

    def _setup_outlook(self):
        """Configure Outlook"""
        print("\n📧 Outlook/Microsoft 365 Setup")
        print("To use Outlook, you need to register an app in Azure AD.")
        print("Follow: https://learn.microsoft.com/en-us/graph/auth-register-app-v2")

        setup = input("\nDo you have Outlook OAuth credentials? (y/N): ").strip().lower()

        if setup == 'y':
            client_id = input("Application (client) ID: ").strip()
            client_secret = input("Client Secret: ").strip()
            tenant_id = input("Directory (tenant) ID: ").strip()

            if client_id and client_secret and tenant_id:
                self.config["OUTLOOK_ENABLED"] = "true"
                self.config["OUTLOOK_CLIENT_ID"] = client_id
                self.config["OUTLOOK_CLIENT_SECRET"] = client_secret
                self.config["OUTLOOK_TENANT_ID"] = tenant_id
                print("✓ Outlook configured")
        else:
            print("Skipping Outlook. You can configure this later.")

            # Suggest forwarding fallback
            suggest_forward = input("\nWould you like to set up email forwarding fallback? (y/N): ").strip().lower()
            if suggest_forward == 'y':
                forward_email = input("Enter email address for forwarding: ").strip()
                if forward_email:
                    self.config["FORWARD_EMAIL_ENABLED"] = "true"
                    self.config["FORWARD_EMAIL_ADDRESS"] = forward_email
                    print(f"✓ Forwarding configured to {forward_email}")
                    print("\n📝 Next steps:")
                    print("  1. Set up a rule in Outlook to forward emails")
                    print("  2. Configure the forwarding inbox in Gmail")

    def _setup_google_tasks(self):
        """Configure Google Tasks"""
        setup = input("Enable Google Tasks integration? (y/N): ").strip().lower()

        if setup == 'y':
            print("\nYou'll need OAuth credentials for Google Tasks.")
            print("Use the same credentials as Gmail or create new ones.")

            client_id = input("Client ID (or press Enter to use Gmail credentials): ").strip()

            if client_id:
                client_secret = input("Client Secret: ").strip()
                self.config["GOOGLE_TASKS_ENABLED"] = "true"
                self.config["GOOGLE_TASKS_CLIENT_ID"] = client_id
                self.config["GOOGLE_TASKS_CLIENT_SECRET"] = client_secret
                print("✓ Google Tasks configured")
            elif self.config.get("GMAIL_CLIENT_ID"):
                self.config["GOOGLE_TASKS_ENABLED"] = "true"
                self.config["GOOGLE_TASKS_CLIENT_ID"] = self.config["GMAIL_CLIENT_ID"]
                self.config["GOOGLE_TASKS_CLIENT_SECRET"] = self.config["GMAIL_CLIENT_SECRET"]
                print("✓ Google Tasks configured (using Gmail credentials)")
            else:
                print("Skipping Google Tasks.")
        else:
            print("Google Tasks disabled.")

    def _setup_whoop(self):
        """Configure Whoop"""
        setup = input("Enable Whoop health tracking? (y/N): ").strip().lower()

        if setup == 'y':
            username = input("Whoop username/email: ").strip()
            password = input("Whoop password: ").strip()

            if username and password:
                self.config["WHOOP_ENABLED"] = "true"
                self.config["WHOOP_USERNAME"] = username
                self.config["WHOOP_PASSWORD"] = password
                self.config["ENABLE_HEALTH_SCHEDULING"] = "true"
                print("✓ Whoop configured")
        else:
            print("Whoop disabled.")

    def _setup_communication(self):
        """Configure communication platforms"""
        slack = input("Add Slack webhook? (y/N): ").strip().lower()
        if slack == 'y':
            webhook = input("Slack webhook URL: ").strip()
            if webhook:
                self.config["SLACK_ENABLED"] = "true"
                self.config["SLACK_WEBHOOK_URL"] = webhook
                print("✓ Slack configured")

        discord = input("\nAdd Discord webhook? (y/N): ").strip().lower()
        if discord == 'y':
            webhook = input("Discord webhook URL: ").strip()
            if webhook:
                self.config["DISCORD_ENABLED"] = "true"
                self.config["DISCORD_WEBHOOK_URL"] = webhook
                print("✓ Discord configured")

        teams = input("\nAdd Microsoft Teams webhook? (y/N): ").strip().lower()
        if teams == 'y':
            webhook = input("Teams webhook URL: ").strip()
            if webhook:
                self.config["TEAMS_ENABLED"] = "true"
                self.config["TEAMS_WEBHOOK_URL"] = webhook
                print("✓ Teams configured")

    def _save_configuration(self):
        """Save configuration to .env file"""
        # Generate encryption key
        encryption_key = Fernet.generate_key().decode()
        self.config["ENCRYPTION_KEY"] = encryption_key

        # Generate secret key
        import secrets
        self.config["SECRET_KEY"] = secrets.token_urlsafe(32)

        # Default settings
        self.config.setdefault("HOST", "0.0.0.0")
        self.config.setdefault("PORT", "8000")
        self.config.setdefault("DEBUG", "true")
        self.config.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./data/jarvis.db")
        self.config.setdefault("LOG_LEVEL", "INFO")
        self.config.setdefault("LOG_FILE", "logs/jarvis.log")

        # Feature flags
        self.config.setdefault("ENABLE_EMAIL_AUTO_DRAFT", "false")
        self.config.setdefault("ENABLE_TASK_AUTO_CREATE", "true")
        self.config.setdefault("ENABLE_MORNING_BRIEF", "true")

        # Write to .env file
        with open(self.env_path, 'w') as f:
            f.write("# Jarvis AI Assistant Configuration\n")
            f.write("# Generated by Setup Wizard\n\n")

            for key, value in self.config.items():
                f.write(f"{key}={value}\n")

        # Set file permissions (Unix only)
        try:
            os.chmod(self.env_path, 0o600)  # Read/write for owner only
        except:
            pass

        logger.info("Configuration saved to .env file")

    def test_configuration(self) -> Dict[str, Any]:
        """Test all configured services"""
        results = {
            "ai": {"status": "not_tested", "message": ""},
            "gmail": {"status": "not_tested", "message": ""},
            "outlook": {"status": "not_tested", "message": ""},
            "google_tasks": {"status": "not_tested", "message": ""},
            "whoop": {"status": "not_tested", "message": ""}
        }

        # Test AI provider
        try:
            from config.settings import settings
            if settings.ai_provider == "anthropic" and settings.anthropic_api_key:
                from anthropic import Anthropic
                client = Anthropic(api_key=settings.anthropic_api_key)
                client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=10,
                    messages=[{"role": "user", "content": "test"}]
                )
                results["ai"] = {"status": "success", "message": "Anthropic API working"}
            elif settings.ai_provider == "openai" and settings.openai_api_key:
                from openai import OpenAI
                client = OpenAI(api_key=settings.openai_api_key)
                client.chat.completions.create(
                    model="gpt-4-turbo",
                    max_tokens=10,
                    messages=[{"role": "user", "content": "test"}]
                )
                results["ai"] = {"status": "success", "message": "OpenAI API working"}
        except Exception as e:
            results["ai"] = {"status": "error", "message": str(e)}

        return results


if __name__ == "__main__":
    wizard = SetupWizard()
    wizard.run_interactive_setup()
