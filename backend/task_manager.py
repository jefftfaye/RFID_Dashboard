"""
Task and Project Manager with Google Tasks sync
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from backend.database.models import Task, Project, TaskStatus, ProjectStatus, HealthMetric
from config.settings import settings
from backend.utils.logger import logger


class TaskManager:
    """Manage tasks with Google Tasks synchronization"""

    def __init__(self):
        self.google_service = None

    async def initialize_google_tasks(self) -> bool:
        """Initialize Google Tasks API connection"""
        if not settings.google_tasks_enabled or not settings.google_tasks_refresh_token:
            logger.info("Google Tasks not configured")
            return False

        try:
            creds = Credentials(
                token=None,
                refresh_token=settings.google_tasks_refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=settings.google_tasks_client_id,
                client_secret=settings.google_tasks_client_secret
            )

            self.google_service = build('tasks', 'v1', credentials=creds)
            logger.info("Google Tasks integration enabled")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize Google Tasks: {e}")
            return False

    async def sync_with_google_tasks(self, db: AsyncSession):
        """Sync tasks bidirectionally with Google Tasks"""
        if not self.google_service:
            return

        try:
            # Get all task lists
            results = self.google_service.tasklists().list().execute()
            task_lists = results.get('items', [])

            for task_list in task_lists:
                # Find or create project
                project_name = task_list['title']
                result = await db.execute(
                    select(Project).where(Project.name == project_name)
                )
                project = result.scalar_one_or_none()

                if not project:
                    project = Project(
                        name=project_name,
                        google_task_list_id=task_list['id'],
                        status=ProjectStatus.ACTIVE
                    )
                    db.add(project)
                    await db.flush()

                # Get tasks from this list
                tasks_result = self.google_service.tasks().list(
                    tasklist=task_list['id']
                ).execute()

                google_tasks = tasks_result.get('items', [])

                for gtask in google_tasks:
                    # Check if task exists locally
                    result = await db.execute(
                        select(Task).where(Task.google_task_id == gtask['id'])
                    )
                    local_task = result.scalar_one_or_none()

                    if local_task:
                        # Update existing task
                        local_task.title = gtask.get('title', '')
                        local_task.description = gtask.get('notes', '')
                        local_task.status = TaskStatus.COMPLETED if gtask.get('status') == 'completed' else TaskStatus.TODO
                        if gtask.get('due'):
                            local_task.due_date = datetime.fromisoformat(gtask['due'].replace('Z', '+00:00'))
                    else:
                        # Create new task
                        new_task = Task(
                            title=gtask.get('title', ''),
                            description=gtask.get('notes', ''),
                            status=TaskStatus.COMPLETED if gtask.get('status') == 'completed' else TaskStatus.TODO,
                            project_id=project.id,
                            google_task_id=gtask['id']
                        )
                        if gtask.get('due'):
                            new_task.due_date = datetime.fromisoformat(gtask['due'].replace('Z', '+00:00'))
                        db.add(new_task)

            await db.commit()
            logger.info("Synced with Google Tasks successfully")

        except Exception as e:
            logger.error(f"Error syncing with Google Tasks: {e}")
            await db.rollback()

    async def create_task(
        self,
        db: AsyncSession,
        title: str,
        description: Optional[str] = None,
        project_id: Optional[int] = None,
        due_date: Optional[datetime] = None,
        priority: int = 0,
        sync_to_google: bool = True
    ) -> Task:
        """Create a new task"""
        task = Task(
            title=title,
            description=description,
            project_id=project_id,
            due_date=due_date,
            priority=priority,
            status=TaskStatus.TODO
        )

        db.add(task)
        await db.flush()

        # Sync to Google Tasks if enabled
        if sync_to_google and self.google_service and project_id:
            try:
                project = await db.get(Project, project_id)
                if project and project.google_task_list_id:
                    google_task = {
                        'title': title,
                        'notes': description or '',
                    }
                    if due_date:
                        google_task['due'] = due_date.isoformat()

                    result = self.google_service.tasks().insert(
                        tasklist=project.google_task_list_id,
                        body=google_task
                    ).execute()

                    task.google_task_id = result['id']

            except Exception as e:
                logger.error(f"Failed to sync task to Google: {e}")

        await db.commit()
        logger.info(f"Created task: {title}")
        return task

    async def schedule_tasks_with_health(
        self,
        db: AsyncSession,
        health_data: Optional[HealthMetric] = None
    ):
        """
        Smart task scheduling based on health metrics
        Schedule high-priority tasks during high-recovery periods
        """
        if not health_data or not settings.enable_health_scheduling:
            return

        try:
            # Get unscheduled tasks
            result = await db.execute(
                select(Task).where(
                    and_(
                        Task.status == TaskStatus.TODO,
                        Task.scheduled_date.is_(None)
                    )
                ).order_by(Task.priority.desc())
            )
            tasks = result.scalars().all()

            # Determine optimal scheduling based on recovery
            recovery = health_data.recovery_score or 50

            if recovery >= 67:
                # High recovery - schedule intensive tasks
                work_hours = 8
                intensity = "high"
            elif recovery >= 34:
                # Medium recovery - moderate workload
                work_hours = 6
                intensity = "moderate"
            else:
                # Low recovery - light workload
                work_hours = 4
                intensity = "low"

            logger.info(f"Recovery: {recovery}% - Recommended: {work_hours}h at {intensity} intensity")

            # Schedule tasks for today
            current_time = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
            minutes_available = work_hours * 60

            for task in tasks:
                if minutes_available <= 0:
                    break

                # Estimate task duration
                est_minutes = task.estimated_minutes or 30

                # Only schedule if high recovery or high priority
                if recovery >= 50 or task.priority >= 2:
                    task.scheduled_date = current_time
                    current_time += timedelta(minutes=est_minutes + 15)  # +15 for breaks
                    minutes_available -= (est_minutes + 15)

            await db.commit()
            logger.info(f"Scheduled {len([t for t in tasks if t.scheduled_date])} tasks based on health data")

        except Exception as e:
            logger.error(f"Error scheduling tasks with health data: {e}")
            await db.rollback()

    async def get_tasks_by_status(
        self,
        db: AsyncSession,
        status: Optional[TaskStatus] = None,
        project_id: Optional[int] = None
    ) -> List[Task]:
        """Get tasks filtered by status and/or project"""
        query = select(Task)

        if status:
            query = query.where(Task.status == status)
        if project_id:
            query = query.where(Task.project_id == project_id)

        query = query.order_by(Task.priority.desc(), Task.due_date.asc())

        result = await db.execute(query)
        return result.scalars().all()

    async def update_task_status(
        self,
        db: AsyncSession,
        task_id: int,
        new_status: TaskStatus
    ) -> Optional[Task]:
        """Update task status"""
        task = await db.get(Task, task_id)
        if not task:
            return None

        task.status = new_status
        if new_status == TaskStatus.COMPLETED:
            task.completed_at = datetime.utcnow()

        # Sync to Google Tasks if enabled
        if self.google_service and task.google_task_id:
            try:
                project = await db.get(Project, task.project_id) if task.project_id else None
                if project and project.google_task_list_id:
                    google_task = {
                        'status': 'completed' if new_status == TaskStatus.COMPLETED else 'needsAction'
                    }
                    self.google_service.tasks().update(
                        tasklist=project.google_task_list_id,
                        task=task.google_task_id,
                        body=google_task
                    ).execute()

            except Exception as e:
                logger.error(f"Failed to sync task status to Google: {e}")

        await db.commit()
        return task


class ProjectManager:
    """Manage projects"""

    async def create_project(
        self,
        db: AsyncSession,
        name: str,
        description: Optional[str] = None,
        client_name: Optional[str] = None,
        budget: Optional[float] = None,
        due_date: Optional[datetime] = None
    ) -> Project:
        """Create a new project"""
        project = Project(
            name=name,
            description=description,
            client_name=client_name,
            budget=budget,
            due_date=due_date,
            status=ProjectStatus.ACTIVE
        )

        db.add(project)
        await db.commit()
        logger.info(f"Created project: {name}")
        return project

    async def get_active_projects(self, db: AsyncSession) -> List[Project]:
        """Get all active projects"""
        result = await db.execute(
            select(Project).where(Project.status == ProjectStatus.ACTIVE)
        )
        return result.scalars().all()

    async def update_project_progress(self, db: AsyncSession, project_id: int):
        """Update project progress based on completed tasks"""
        project = await db.get(Project, project_id)
        if not project:
            return

        # Count total and completed tasks
        total_tasks_result = await db.execute(
            select(Task).where(Task.project_id == project_id)
        )
        total_tasks = len(total_tasks_result.scalars().all())

        completed_tasks_result = await db.execute(
            select(Task).where(
                and_(
                    Task.project_id == project_id,
                    Task.status == TaskStatus.COMPLETED
                )
            )
        )
        completed_tasks = len(completed_tasks_result.scalars().all())

        if total_tasks > 0:
            project.progress_percentage = (completed_tasks / total_tasks) * 100
        else:
            project.progress_percentage = 0

        await db.commit()


# Global instances
task_manager = TaskManager()
project_manager = ProjectManager()
