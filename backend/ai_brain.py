"""
AI Brain - Integration with Claude/GPT for intelligent processing
"""
from typing import Dict, List, Optional, Any
from anthropic import Anthropic
from openai import OpenAI
from config.settings import settings
from backend.utils.logger import logger
from backend.database.models import EmailCategory


class AIBrain:
    """Central AI processing engine"""

    def __init__(self):
        self.provider = settings.ai_provider
        self.model = settings.ai_model

        if self.provider == "anthropic":
            if not settings.anthropic_api_key:
                raise ValueError("Anthropic API key not configured")
            self.client = Anthropic(api_key=settings.anthropic_api_key)
        elif self.provider == "openai":
            if not settings.openai_api_key:
                raise ValueError("OpenAI API key not configured")
            self.client = OpenAI(api_key=settings.openai_api_key)
        else:
            raise ValueError(f"Unknown AI provider: {self.provider}")

        logger.info(f"AI Brain initialized with {self.provider} ({self.model})")

    async def classify_email(
        self,
        subject: str,
        sender: str,
        preview: str,
        is_corporate: bool = False
    ) -> Dict[str, Any]:
        """
        Classify email and extract key information

        Returns:
            {
                "category": EmailCategory,
                "is_urgent": bool,
                "confidence": float,
                "summary": str,
                "action_items": List[str],
                "suggested_project": str | None
            }
        """
        prompt = f"""Analyze this email and provide classification:

Subject: {subject}
From: {sender}
Preview: {preview}
Is Corporate Email: {is_corporate}

Please classify this email and provide:
1. Category (urgent, invoice, rfq, meeting, project, spam, newsletter, normal)
2. Urgency level (true/false)
3. Brief summary (1-2 sentences)
4. Action items if any
5. Suggested project name if this relates to a specific project

Respond in JSON format:
{{
    "category": "category_name",
    "is_urgent": true/false,
    "confidence": 0.0-1.0,
    "summary": "brief summary",
    "action_items": ["item1", "item2"],
    "suggested_project": "project name or null"
}}"""

        try:
            if self.provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                )
                content = response.content[0].text
            else:  # openai
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content

            import json
            result = json.loads(content)

            # Validate and convert category
            category_map = {
                "urgent": EmailCategory.URGENT,
                "invoice": EmailCategory.INVOICE,
                "rfq": EmailCategory.RFQ,
                "meeting": EmailCategory.MEETING,
                "project": EmailCategory.PROJECT,
                "spam": EmailCategory.SPAM,
                "newsletter": EmailCategory.NEWSLETTER,
                "normal": EmailCategory.NORMAL
            }
            result["category"] = category_map.get(
                result.get("category", "normal").lower(),
                EmailCategory.NORMAL
            )

            logger.info(f"Email classified as {result['category']} (confidence: {result.get('confidence', 0)})")
            return result

        except Exception as e:
            logger.error(f"Error classifying email: {e}")
            return {
                "category": EmailCategory.NORMAL,
                "is_urgent": False,
                "confidence": 0.0,
                "summary": preview[:200],
                "action_items": [],
                "suggested_project": None
            }

    async def draft_email_response(
        self,
        original_subject: str,
        original_content: str,
        context: Optional[str] = None
    ) -> str:
        """
        Draft a professional email response

        Args:
            original_subject: Subject of original email
            original_content: Content of original email
            context: Additional context about the conversation or project

        Returns:
            Drafted response text
        """
        prompt = f"""Draft a professional email response to this email:

Subject: {original_subject}

Original Email:
{original_content}

{f"Context: {context}" if context else ""}

Please draft a professional, concise response. Keep it friendly but business-appropriate.
Only return the email body, no subject line."""

        try:
            if self.provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2048,
                    messages=[{"role": "user", "content": prompt}]
                )
                draft = response.content[0].text
            else:  # openai
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}]
                )
                draft = response.choices[0].message.content

            logger.info("Email response drafted successfully")
            return draft

        except Exception as e:
            logger.error(f"Error drafting email response: {e}")
            return ""

    async def generate_morning_brief(
        self,
        emails: List[Dict],
        tasks: List[Dict],
        calendar_events: List[Dict],
        health_data: Optional[Dict] = None
    ) -> str:
        """Generate a morning briefing summary"""

        prompt = f"""Create a concise morning briefing based on this information:

EMAILS ({len(emails)} new):
{self._format_emails(emails)}

TASKS ({len(tasks)} pending):
{self._format_tasks(tasks)}

CALENDAR ({len(calendar_events)} events):
{self._format_calendar(calendar_events)}

{f"HEALTH DATA:\\n{self._format_health(health_data)}" if health_data else ""}

Please create a brief, actionable morning summary highlighting:
1. Most urgent items
2. Key meetings or deadlines
3. Suggested priorities for the day
4. Any health-based recommendations

Keep it under 300 words."""

        try:
            if self.provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                )
                brief = response.content[0].text
            else:  # openai
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}]
                )
                brief = response.choices[0].message.content

            logger.info("Morning brief generated successfully")
            return brief

        except Exception as e:
            logger.error(f"Error generating morning brief: {e}")
            return "Unable to generate morning brief at this time."

    def _format_emails(self, emails: List[Dict]) -> str:
        """Format emails for prompt"""
        if not emails:
            return "No new emails"
        return "\n".join([
            f"- [{e.get('category', 'normal')}] From {e.get('sender')}: {e.get('subject')}"
            for e in emails[:10]  # Limit to 10 most recent
        ])

    def _format_tasks(self, tasks: List[Dict]) -> str:
        """Format tasks for prompt"""
        if not tasks:
            return "No pending tasks"
        return "\n".join([
            f"- [{t.get('priority', 'normal')}] {t.get('title')}"
            for t in tasks[:10]
        ])

    def _format_calendar(self, events: List[Dict]) -> str:
        """Format calendar events for prompt"""
        if not events:
            return "No events scheduled"
        return "\n".join([
            f"- {e.get('time')}: {e.get('title')}"
            for e in events[:5]
        ])

    def _format_health(self, health: Dict) -> str:
        """Format health data for prompt"""
        if not health:
            return ""
        return f"Recovery Score: {health.get('recovery_score', 'N/A')}%, Sleep: {health.get('sleep_hours', 'N/A')}h"


# Global instance
ai_brain = AIBrain()
