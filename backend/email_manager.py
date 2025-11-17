"""
Email Manager - Multi-source email monitoring with intelligent fallbacks
Supports: Gmail, Outlook OAuth, Email Forwarding, Calendar ICS, Browser Extension
"""
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from email.mime.text import MIMEText
import base64
import re

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from msal import ConfidentialClientApplication
import httpx
from icalendar import Calendar

from config.settings import settings
from backend.utils.logger import logger
from backend.database.models import Email, EmailSource, EmailCategory
from backend.ai_brain import ai_brain
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


class EmailSourceManager:
    """Base class for email sources"""

    def __init__(self, source_type: EmailSource):
        self.source_type = source_type
        self.is_available = False
        self.confidence_level = 0.0  # 0-1, how complete is the data

    async def test_connection(self) -> bool:
        """Test if this source is available"""
        raise NotImplementedError

    async def fetch_emails(self, since: datetime) -> List[Dict[str, Any]]:
        """Fetch emails from this source"""
        raise NotImplementedError


class GmailSource(EmailSourceManager):
    """Gmail API integration"""

    def __init__(self):
        super().__init__(EmailSource.GMAIL)
        self.service = None

    async def test_connection(self) -> bool:
        """Test Gmail connection"""
        if not settings.gmail_enabled or not settings.gmail_refresh_token:
            logger.debug("Gmail not configured")
            return False

        try:
            creds = Credentials(
                token=None,
                refresh_token=settings.gmail_refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=settings.gmail_client_id,
                client_secret=settings.gmail_client_secret
            )

            self.service = build('gmail', 'v1', credentials=creds)
            # Test the connection
            self.service.users().getProfile(userId='me').execute()

            self.is_available = True
            self.confidence_level = 1.0
            logger.info("Gmail source available")
            return True

        except Exception as e:
            logger.error(f"Gmail connection failed: {e}")
            self.is_available = False
            return False

    async def fetch_emails(self, since: datetime) -> List[Dict[str, Any]]:
        """Fetch emails from Gmail"""
        if not self.is_available:
            return []

        try:
            # Calculate query date
            query_date = since.strftime('%Y/%m/%d')
            query = f'after:{query_date}'

            # List messages
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=100
            ).execute()

            messages = results.get('messages', [])
            emails = []

            for msg in messages:
                # Get full message
                message = self.service.users().messages().get(
                    userId='me',
                    id=msg['id'],
                    format='full'
                ).execute()

                email_data = self._parse_gmail_message(message)
                if email_data:
                    emails.append(email_data)

            logger.info(f"Fetched {len(emails)} emails from Gmail")
            return emails

        except Exception as e:
            logger.error(f"Error fetching Gmail emails: {e}")
            return []

    def _parse_gmail_message(self, message: Dict) -> Optional[Dict]:
        """Parse Gmail message to standard format"""
        try:
            headers = {h['name']: h['value'] for h in message['payload']['headers']}

            # Extract body
            body = ""
            if 'parts' in message['payload']:
                for part in message['payload']['parts']:
                    if part['mimeType'] == 'text/plain':
                        body = base64.urlsafe_b64decode(part['body']['data']).decode()
                        break
            elif 'body' in message['payload'] and 'data' in message['payload']['body']:
                body = base64.urlsafe_b64decode(message['payload']['body']['data']).decode()

            return {
                'message_id': message['id'],
                'source': EmailSource.GMAIL,
                'sender': headers.get('From', ''),
                'recipient': headers.get('To', ''),
                'subject': headers.get('Subject', ''),
                'received_at': datetime.fromtimestamp(int(message['internalDate']) / 1000),
                'content': body,
                'preview': body[:500] if body else "",
                'is_corporate': False  # Gmail is personal
            }

        except Exception as e:
            logger.error(f"Error parsing Gmail message: {e}")
            return None


class OutlookSource(EmailSourceManager):
    """Outlook/Microsoft 365 integration via OAuth"""

    def __init__(self):
        super().__init__(EmailSource.OUTLOOK)
        self.access_token = None

    async def test_connection(self) -> bool:
        """Test Outlook connection"""
        if not settings.outlook_enabled or not settings.outlook_client_id:
            logger.debug("Outlook not configured")
            return False

        try:
            # Try to get access token
            app = ConfidentialClientApplication(
                settings.outlook_client_id,
                authority=f"https://login.microsoftonline.com/{settings.outlook_tenant_id}",
                client_credential=settings.outlook_client_secret,
            )

            # Try to acquire token
            if settings.outlook_refresh_token:
                result = app.acquire_token_by_refresh_token(
                    settings.outlook_refresh_token,
                    scopes=["https://graph.microsoft.com/.default"]
                )

                if "access_token" in result:
                    self.access_token = result["access_token"]
                    self.is_available = True
                    self.confidence_level = 1.0
                    logger.info("Outlook source available (OAuth)")
                    return True

            logger.warning("Outlook OAuth not fully configured")
            self.is_available = False
            return False

        except Exception as e:
            logger.error(f"Outlook connection failed: {e}")
            logger.info("Fallback: Consider using email forwarding or calendar ICS for corporate emails")
            self.is_available = False
            return False

    async def fetch_emails(self, since: datetime) -> List[Dict[str, Any]]:
        """Fetch emails from Outlook via Microsoft Graph API"""
        if not self.is_available:
            return []

        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    'Authorization': f'Bearer {self.access_token}',
                    'Content-Type': 'application/json'
                }

                # Query for emails
                filter_date = since.strftime('%Y-%m-%dT%H:%M:%SZ')
                url = f"https://graph.microsoft.com/v1.0/me/messages?$filter=receivedDateTime ge {filter_date}&$top=100"

                response = await client.get(url, headers=headers)
                response.raise_for_status()

                messages = response.json().get('value', [])
                emails = []

                for msg in messages:
                    email_data = self._parse_outlook_message(msg)
                    if email_data:
                        emails.append(email_data)

                logger.info(f"Fetched {len(emails)} emails from Outlook")
                return emails

        except Exception as e:
            logger.error(f"Error fetching Outlook emails: {e}")
            return []

    def _parse_outlook_message(self, message: Dict) -> Optional[Dict]:
        """Parse Outlook message to standard format"""
        try:
            return {
                'message_id': message['id'],
                'source': EmailSource.OUTLOOK,
                'sender': message['from']['emailAddress']['address'],
                'recipient': message['toRecipients'][0]['emailAddress']['address'] if message.get('toRecipients') else '',
                'subject': message.get('subject', ''),
                'received_at': datetime.fromisoformat(message['receivedDateTime'].replace('Z', '+00:00')),
                'content': message.get('body', {}).get('content', ''),
                'preview': message.get('bodyPreview', ''),
                'is_corporate': True  # Outlook is corporate
            }

        except Exception as e:
            logger.error(f"Error parsing Outlook message: {e}")
            return None


class ForwardedEmailSource(EmailSourceManager):
    """
    Fallback: Monitor a forwarding email address
    User can set up rules to auto-forward corporate emails
    """

    def __init__(self):
        super().__init__(EmailSource.FORWARD)

    async def test_connection(self) -> bool:
        """Check if forwarding is configured"""
        if not settings.forward_email_enabled or not settings.forward_email_address:
            return False

        # This would use the same Gmail/IMAP to check the forwarding inbox
        self.is_available = True
        self.confidence_level = 0.7  # Lower confidence - depends on forwarding rules
        logger.info("Email forwarding fallback available")
        return True

    async def fetch_emails(self, since: datetime) -> List[Dict[str, Any]]:
        """Fetch forwarded emails"""
        # Implementation would be similar to Gmail but marks emails as corporate
        # based on original sender patterns
        return []


class CalendarICSSource(EmailSourceManager):
    """
    Fallback: Parse meeting invites from calendar ICS feed
    Many corporate calendars allow read-only ICS publishing
    """

    def __init__(self):
        super().__init__(EmailSource.OUTLOOK)
        self.ics_url = settings.google_calendar_ics_url

    async def test_connection(self) -> bool:
        """Test ICS feed access"""
        if not self.ics_url:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.ics_url, timeout=10.0)
                response.raise_for_status()

            self.is_available = True
            self.confidence_level = 0.5  # Only gets meeting invites
            logger.info("Calendar ICS fallback available")
            return True

        except Exception as e:
            logger.error(f"Calendar ICS connection failed: {e}")
            return False

    async def fetch_emails(self, since: datetime) -> List[Dict[str, Any]]:
        """Extract meeting invites from calendar"""
        if not self.is_available:
            return []

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.ics_url)
                cal = Calendar.from_ical(response.content)

            emails = []
            for component in cal.walk():
                if component.name == "VEVENT":
                    # Convert calendar event to pseudo-email
                    start = component.get('dtstart').dt
                    if isinstance(start, datetime) and start >= since:
                        email_data = {
                            'message_id': f"cal_{component.get('uid')}",
                            'source': EmailSource.OUTLOOK,
                            'sender': str(component.get('organizer', '')),
                            'recipient': 'me',
                            'subject': f"Meeting: {component.get('summary', '')}",
                            'received_at': start,
                            'content': f"Meeting at {start}\n\n{component.get('description', '')}",
                            'preview': str(component.get('summary', ''))[:500],
                            'is_corporate': True
                        }
                        emails.append(email_data)

            logger.info(f"Extracted {len(emails)} meeting invites from calendar")
            return emails

        except Exception as e:
            logger.error(f"Error parsing calendar ICS: {e}")
            return []


class EmailManager:
    """
    Unified email manager with intelligent multi-source support
    Auto-detects available sources and combines data
    """

    def __init__(self):
        self.sources: List[EmailSourceManager] = []
        self.initialized = False

    async def initialize(self):
        """Initialize and test all email sources"""
        logger.info("Initializing email sources...")

        # Initialize all possible sources
        potential_sources = [
            GmailSource(),
            OutlookSource(),
            ForwardedEmailSource(),
            CalendarICSSource(),
        ]

        # Test each source
        for source in potential_sources:
            try:
                if await source.test_connection():
                    self.sources.append(source)
                    logger.info(f"✓ {source.source_type.value} available (confidence: {source.confidence_level:.0%})")
            except Exception as e:
                logger.error(f"✗ {source.source_type.value} failed: {e}")

        if not self.sources:
            logger.warning("⚠ No email sources available!")
            logger.info("Setup recommendations:")
            logger.info("  1. Configure Gmail for personal emails")
            logger.info("  2. For corporate Outlook:")
            logger.info("     - Try OAuth setup in setup wizard")
            logger.info("     - Set up auto-forwarding rules to Gmail")
            logger.info("     - Publish calendar as ICS feed")
            logger.info("     - Use browser extension (coming soon)")
        else:
            logger.info(f"📧 Email system ready with {len(self.sources)} source(s)")

        self.initialized = True

    async def fetch_all_emails(
        self,
        since: Optional[datetime] = None,
        db: Optional[AsyncSession] = None
    ) -> List[Email]:
        """
        Fetch emails from all available sources and process with AI

        Args:
            since: Fetch emails since this datetime (default: last 24h)
            db: Database session for storing emails

        Returns:
            List of processed Email objects
        """
        if not self.initialized:
            await self.initialize()

        if since is None:
            since = datetime.utcnow() - timedelta(hours=24)

        all_emails = []

        # Fetch from all sources in parallel
        tasks = [source.fetch_emails(since) for source in self.sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for source, result in zip(self.sources, results):
            if isinstance(result, Exception):
                logger.error(f"Error fetching from {source.source_type}: {result}")
                continue

            for email_data in result:
                # Process with AI
                classification = await ai_brain.classify_email(
                    subject=email_data['subject'],
                    sender=email_data['sender'],
                    preview=email_data['preview'],
                    is_corporate=email_data.get('is_corporate', False)
                )

                # Create Email object
                email = Email(
                    message_id=email_data['message_id'],
                    source=email_data['source'],
                    sender=email_data['sender'],
                    recipient=email_data['recipient'],
                    subject=email_data['subject'],
                    received_at=email_data['received_at'],
                    preview=email_data['preview'],
                    full_content=email_data['content'] if not email_data.get('is_corporate') else None,
                    is_corporate=email_data.get('is_corporate', False),
                    category=classification['category'],
                    is_urgent=classification['is_urgent'],
                    confidence_score=classification.get('confidence', 0.0),
                    ai_summary=classification.get('summary'),
                    extracted_action_items=classification.get('action_items'),
                )

                all_emails.append(email)

        # Store in database if session provided
        if db and all_emails:
            try:
                for email in all_emails:
                    # Check if email already exists
                    result = await db.execute(
                        select(Email).where(Email.message_id == email.message_id)
                    )
                    existing = result.scalar_one_or_none()

                    if not existing:
                        db.add(email)

                await db.commit()
                logger.info(f"Stored {len(all_emails)} new emails in database")

            except Exception as e:
                logger.error(f"Error storing emails: {e}")
                await db.rollback()

        return all_emails

    def get_source_status(self) -> Dict[str, Any]:
        """Get status of all email sources"""
        return {
            "total_sources": len(self.sources),
            "sources": [
                {
                    "type": source.source_type.value,
                    "available": source.is_available,
                    "confidence": source.confidence_level
                }
                for source in self.sources
            ],
            "overall_confidence": sum(s.confidence_level for s in self.sources) / max(len(self.sources), 1)
        }


# Global instance
email_manager = EmailManager()
