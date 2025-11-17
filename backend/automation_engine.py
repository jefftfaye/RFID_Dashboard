"""
Automation Engine - Intelligent automation workflows
"""
from typing import Optional, Dict, Any, List
from datetime import datetime, time
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import asyncio

from backend.database.models import (
    Email, Task, Project, AutomationLog,
    EmailCategory, TaskStatus
)
from backend.ai_brain import ai_brain
from backend.email_manager import email_manager
from backend.task_manager import task_manager
from backend.utils.logger import logger
from config.settings import settings


class AutomationEngine:
    """Handles automated tasks and workflows"""

    def __init__(self):
        self.running = False

    async def start_background_tasks(self):
        """Start all background automation tasks"""
        self.running = True
        logger.info("🤖 Starting automation engine...")

        # Run tasks concurrently
        await asyncio.gather(
            self._email_monitoring_loop(),
            self._morning_brief_scheduler(),
            self._health_based_scheduling_loop(),
            return_exceptions=True
        )

    async def stop_background_tasks(self):
        """Stop all background tasks"""
        self.running = False
        logger.info("Stopping automation engine...")

    async def _email_monitoring_loop(self):
        """Continuous email monitoring"""
        while self.running:
            try:
                from backend.database import AsyncSessionLocal

                async with AsyncSessionLocal() as db:
                    # Fetch new emails
                    emails = await email_manager.fetch_all_emails(db=db)

                    # Process each email
                    for email in emails:
                        await self._process_new_email(email, db)

                # Wait before next check
                await asyncio.sleep(settings.gmail_check_interval)

            except Exception as e:
                logger.error(f"Error in email monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait a minute before retrying

    async def _process_new_email(self, email: Email, db: AsyncSession):
        """Process a newly received email"""
        try:
            # Auto-create task from action items
            if settings.enable_task_auto_create and email.extracted_action_items:
                for action_item in email.extracted_action_items:
                    await self._create_task_from_email(email, action_item, db)

            # Handle RFQ/Quote requests
            if email.category == EmailCategory.RFQ:
                await self._handle_rfq(email, db)

            # Handle invoice emails
            if email.category == EmailCategory.INVOICE:
                await self._handle_invoice(email, db)

            # Send urgent notifications
            if email.is_urgent:
                await self._send_urgent_notification(email)

            # Log automation
            await self._log_automation(
                db=db,
                action_type="email_processed",
                triggered_by=f"email_{email.id}",
                description=f"Processed email: {email.subject}",
                success=True
            )

        except Exception as e:
            logger.error(f"Error processing email {email.id}: {e}")
            await self._log_automation(
                db=db,
                action_type="email_processed",
                triggered_by=f"email_{email.id}",
                description=f"Failed to process email: {email.subject}",
                success=False,
                error_message=str(e)
            )

    async def _create_task_from_email(
        self,
        email: Email,
        action_item: str,
        db: AsyncSession
    ):
        """Create a task from an email action item"""
        try:
            # Determine project if suggested
            project_id = email.project_id if email.project_id else None

            # Create task
            task = await task_manager.create_task(
                db=db,
                title=action_item,
                description=f"From email: {email.subject}\nSender: {email.sender}",
                project_id=project_id,
                priority=2 if email.is_urgent else 1
            )

            task.created_from_email_id = email.id
            await db.commit()

            logger.info(f"Created task from email: {action_item}")

            await self._log_automation(
                db=db,
                action_type="task_auto_created",
                triggered_by=f"email_{email.id}",
                description=f"Created task: {action_item}",
                success=True,
                output_data={"task_id": task.id}
            )

        except Exception as e:
            logger.error(f"Error creating task from email: {e}")

    async def _handle_rfq(self, email: Email, db: AsyncSession):
        """Handle RFQ/Quote request"""
        logger.info(f"RFQ detected from {email.sender}")

        # Create task for quote preparation
        await task_manager.create_task(
            db=db,
            title=f"Prepare quote for {email.sender}",
            description=f"RFQ received: {email.subject}\n\n{email.preview}",
            priority=2,  # High priority
        )

        # TODO: In future, auto-generate quote template
        if settings.enable_invoice_auto_generate:
            pass  # Placeholder for quote generation

        await self._log_automation(
            db=db,
            action_type="rfq_detected",
            triggered_by=f"email_{email.id}",
            description=f"RFQ from {email.sender}",
            success=True
        )

    async def _handle_invoice(self, email: Email, db: AsyncSession):
        """Handle invoice-related email"""
        logger.info(f"Invoice email detected from {email.sender}")

        # Create task for invoice review
        await task_manager.create_task(
            db=db,
            title=f"Review invoice from {email.sender}",
            description=f"Invoice email: {email.subject}",
            priority=1
        )

        await self._log_automation(
            db=db,
            action_type="invoice_detected",
            triggered_by=f"email_{email.id}",
            description=f"Invoice from {email.sender}",
            success=True
        )

    async def _send_urgent_notification(self, email: Email):
        """Send notification for urgent email"""
        message = f"🚨 Urgent Email\nFrom: {email.sender}\nSubject: {email.subject}"

        # Send to configured channels
        if settings.slack_enabled and settings.slack_webhook_url:
            await self._send_slack_notification(message)

        if settings.discord_enabled and settings.discord_webhook_url:
            await self._send_discord_notification(message)

        if settings.teams_enabled and settings.teams_webhook_url:
            await self._send_teams_notification(message)

        logger.info(f"Sent urgent notification for email: {email.subject}")

    async def _send_slack_notification(self, message: str):
        """Send Slack notification"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    settings.slack_webhook_url,
                    json={"text": message}
                )
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")

    async def _send_discord_notification(self, message: str):
        """Send Discord notification"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    settings.discord_webhook_url,
                    json={"content": message}
                )
        except Exception as e:
            logger.error(f"Failed to send Discord notification: {e}")

    async def _send_teams_notification(self, message: str):
        """Send Teams notification"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    settings.teams_webhook_url,
                    json={
                        "@type": "MessageCard",
                        "@context": "http://schema.org/extensions",
                        "text": message
                    }
                )
        except Exception as e:
            logger.error(f"Failed to send Teams notification: {e}")

    async def _morning_brief_scheduler(self):
        """Schedule morning briefings"""
        if not settings.enable_morning_brief:
            return

        while self.running:
            try:
                now = datetime.now()
                target_time = time(7, 0)  # 7:00 AM

                # Check if it's time for morning brief
                if now.time().hour == target_time.hour and now.time().minute < 5:
                    from backend.database import AsyncSessionLocal

                    async with AsyncSessionLocal() as db:
                        await self._generate_and_send_morning_brief(db)

                    # Wait until next day
                    await asyncio.sleep(3600 * 23)  # 23 hours
                else:
                    # Check every 5 minutes
                    await asyncio.sleep(300)

            except Exception as e:
                logger.error(f"Error in morning brief scheduler: {e}")
                await asyncio.sleep(300)

    async def _generate_and_send_morning_brief(self, db: AsyncSession):
        """Generate and send morning briefing"""
        try:
            # Get data for brief (implementation from main.py)
            from datetime import timedelta
            from backend.database.models import HealthMetric

            # Get recent emails
            email_result = await db.execute(
                select(Email)
                .where(Email.received_at >= datetime.utcnow() - timedelta(hours=24))
                .order_by(Email.received_at.desc())
            )
            emails = email_result.scalars().all()

            # Get pending tasks
            tasks = await task_manager.get_tasks_by_status(db, TaskStatus.TODO)

            # Get today's health data
            health_result = await db.execute(
                select(HealthMetric)
                .where(HealthMetric.date >= datetime.utcnow().date())
                .order_by(HealthMetric.date.desc())
            )
            health_metric = health_result.scalar_one_or_none()

            # Format data
            email_data = [
                {"sender": e.sender, "subject": e.subject, "category": e.category.value}
                for e in emails[:20]
            ]

            task_data = [
                {"title": t.title, "priority": ["low", "medium", "high", "urgent"][t.priority]}
                for t in tasks[:20]
            ]

            health_data = None
            if health_metric:
                health_data = {
                    "recovery_score": health_metric.recovery_score,
                    "sleep_hours": health_metric.sleep_hours
                }

            # Generate brief
            brief = await ai_brain.generate_morning_brief(
                emails=email_data,
                tasks=task_data,
                calendar_events=[],
                health_data=health_data
            )

            # Send notifications
            message = f"📅 Morning Brief\n\n{brief}"
            await self._send_slack_notification(message)

            await self._log_automation(
                db=db,
                action_type="morning_brief_generated",
                triggered_by="schedule",
                description="Generated morning briefing",
                success=True
            )

            logger.info("Morning brief generated and sent")

        except Exception as e:
            logger.error(f"Error generating morning brief: {e}")

    async def _health_based_scheduling_loop(self):
        """Health-based task scheduling"""
        if not settings.enable_health_scheduling or not settings.whoop_enabled:
            return

        while self.running:
            try:
                from backend.database import AsyncSessionLocal
                from backend.database.models import HealthMetric

                async with AsyncSessionLocal() as db:
                    # Get latest health data
                    result = await db.execute(
                        select(HealthMetric)
                        .order_by(HealthMetric.date.desc())
                        .limit(1)
                    )
                    health_metric = result.scalar_one_or_none()

                    if health_metric:
                        await task_manager.schedule_tasks_with_health(db, health_metric)

                # Run once per day
                await asyncio.sleep(3600 * 24)

            except Exception as e:
                logger.error(f"Error in health-based scheduling: {e}")
                await asyncio.sleep(3600)

    async def _log_automation(
        self,
        db: AsyncSession,
        action_type: str,
        triggered_by: str,
        description: str,
        success: bool,
        error_message: Optional[str] = None,
        output_data: Optional[Dict] = None
    ):
        """Log automation action"""
        log = AutomationLog(
            action_type=action_type,
            triggered_by=triggered_by,
            description=description,
            success=success,
            error_message=error_message,
            output_data=output_data
        )
        db.add(log)
        await db.commit()


# Global instance
automation_engine = AutomationEngine()
