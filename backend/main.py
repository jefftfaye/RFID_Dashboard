"""
Jarvis AI Assistant - Main FastAPI Application
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime, timedelta

from config.settings import settings
from backend.database import init_db, get_db
from backend.database.models import (
    Email, Task, Project, HealthMetric, AutomationLog,
    TaskStatus, ProjectStatus, EmailCategory
)
from backend.email_manager import email_manager
from backend.task_manager import task_manager, project_manager
from backend.ai_brain import ai_brain
from backend.utils.logger import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


# Pydantic models for API
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    project_id: Optional[int] = None
    due_date: Optional[datetime] = None
    priority: int = 0


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    client_name: Optional[str] = None
    budget: Optional[float] = None
    due_date: Optional[datetime] = None


class EmailResponse(BaseModel):
    id: int
    sender: str
    subject: str
    preview: str
    category: str
    is_urgent: bool
    received_at: datetime
    is_corporate: bool

    class Config:
        from_attributes = True


class SetupConfig(BaseModel):
    """Configuration from setup wizard"""
    ai_provider: str
    ai_api_key: str
    gmail_enabled: bool = False
    gmail_credentials: Optional[dict] = None
    outlook_enabled: bool = False
    outlook_credentials: Optional[dict] = None
    google_tasks_enabled: bool = False
    google_tasks_credentials: Optional[dict] = None
    whoop_enabled: bool = False
    whoop_credentials: Optional[dict] = None


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("🚀 Starting Jarvis AI Assistant...")

    # Initialize database
    await init_db()
    logger.info("✓ Database initialized")

    # Initialize email manager
    await email_manager.initialize()

    # Initialize Google Tasks if configured
    await task_manager.initialize_google_tasks()

    logger.info(f"✓ Jarvis is ready at http://{settings.host}:{settings.port}")

    yield

    # Shutdown
    logger.info("👋 Shutting down Jarvis...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Routes
@app.get("/")
async def root():
    """Root endpoint - redirect to setup or dashboard"""
    if not settings.is_setup_complete:
        return RedirectResponse(url="/setup")
    return RedirectResponse(url="/dashboard")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "setup_complete": settings.is_setup_complete,
        "email_configured": settings.has_email_configured
    }


@app.get("/api/status")
async def system_status():
    """Get system status"""
    email_status = email_manager.get_source_status()

    return {
        "email_sources": email_status,
        "google_tasks": task_manager.google_service is not None,
        "ai_provider": settings.ai_provider,
        "features": {
            "email_auto_draft": settings.enable_email_auto_draft,
            "task_auto_create": settings.enable_task_auto_create,
            "morning_brief": settings.enable_morning_brief,
            "health_scheduling": settings.enable_health_scheduling
        }
    }


# Email endpoints
@app.get("/api/emails", response_model=List[EmailResponse])
async def get_emails(
    category: Optional[str] = None,
    urgent_only: bool = False,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """Get emails with optional filters"""
    query = select(Email)

    if category:
        query = query.where(Email.category == EmailCategory[category.upper()])
    if urgent_only:
        query = query.where(Email.is_urgent == True)

    query = query.order_by(Email.received_at.desc()).limit(limit)

    result = await db.execute(query)
    emails = result.scalars().all()

    return emails


@app.post("/api/emails/sync")
async def sync_emails(db: AsyncSession = Depends(get_db)):
    """Manually trigger email sync"""
    try:
        emails = await email_manager.fetch_all_emails(db=db)

        # Broadcast to WebSocket clients
        await manager.broadcast({
            "type": "emails_updated",
            "count": len(emails)
        })

        return {
            "success": True,
            "fetched": len(emails),
            "message": f"Fetched {len(emails)} new emails"
        }

    except Exception as e:
        logger.error(f"Error syncing emails: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/emails/{email_id}/draft-reply")
async def draft_email_reply(
    email_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Draft an AI-generated reply to an email"""
    email = await db.get(Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")

    if email.is_corporate and not settings.enable_email_auto_draft:
        raise HTTPException(
            status_code=403,
            detail="Auto-draft disabled for corporate emails"
        )

    try:
        draft = await ai_brain.draft_email_response(
            original_subject=email.subject,
            original_content=email.full_content or email.preview,
            context=email.ai_summary
        )

        return {
            "success": True,
            "draft": draft
        }

    except Exception as e:
        logger.error(f"Error drafting reply: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Task endpoints
@app.get("/api/tasks")
async def get_tasks(
    status: Optional[str] = None,
    project_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get tasks with optional filters"""
    task_status = TaskStatus[status.upper()] if status else None
    tasks = await task_manager.get_tasks_by_status(db, task_status, project_id)

    return [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "status": t.status.value,
            "priority": t.priority,
            "due_date": t.due_date,
            "scheduled_date": t.scheduled_date,
            "project_id": t.project_id,
            "estimated_minutes": t.estimated_minutes,
            "actual_minutes": t.actual_minutes
        }
        for t in tasks
    ]


@app.post("/api/tasks")
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new task"""
    task = await task_manager.create_task(
        db=db,
        title=task_data.title,
        description=task_data.description,
        project_id=task_data.project_id,
        due_date=task_data.due_date,
        priority=task_data.priority
    )

    await manager.broadcast({
        "type": "task_created",
        "task_id": task.id
    })

    return {"success": True, "task_id": task.id}


@app.patch("/api/tasks/{task_id}/status")
async def update_task_status(
    task_id: int,
    new_status: str,
    db: AsyncSession = Depends(get_db)
):
    """Update task status"""
    try:
        status_enum = TaskStatus[new_status.upper()]
        task = await task_manager.update_task_status(db, task_id, status_enum)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        await manager.broadcast({
            "type": "task_updated",
            "task_id": task_id,
            "status": new_status
        })

        return {"success": True}

    except KeyError:
        raise HTTPException(status_code=400, detail="Invalid status")


@app.post("/api/tasks/sync-google")
async def sync_google_tasks(db: AsyncSession = Depends(get_db)):
    """Sync with Google Tasks"""
    try:
        await task_manager.sync_with_google_tasks(db)
        return {"success": True, "message": "Synced with Google Tasks"}
    except Exception as e:
        logger.error(f"Error syncing Google Tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Project endpoints
@app.get("/api/projects")
async def get_projects(db: AsyncSession = Depends(get_db)):
    """Get all active projects"""
    projects = await project_manager.get_active_projects(db)

    return [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "status": p.status.value,
            "progress_percentage": p.progress_percentage,
            "client_name": p.client_name,
            "budget": p.budget,
            "due_date": p.due_date,
            "estimated_hours": p.estimated_hours,
            "actual_hours": p.actual_hours
        }
        for p in projects
    ]


@app.post("/api/projects")
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new project"""
    project = await project_manager.create_project(
        db=db,
        name=project_data.name,
        description=project_data.description,
        client_name=project_data.client_name,
        budget=project_data.budget,
        due_date=project_data.due_date
    )

    return {"success": True, "project_id": project.id}


# Automation endpoints
@app.get("/api/morning-brief")
async def get_morning_brief(db: AsyncSession = Depends(get_db)):
    """Generate morning briefing"""
    try:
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

        # Format data for AI
        email_data = [
            {
                "sender": e.sender,
                "subject": e.subject,
                "category": e.category.value
            }
            for e in emails[:20]
        ]

        task_data = [
            {
                "title": t.title,
                "priority": ["low", "medium", "high", "urgent"][t.priority]
            }
            for t in tasks[:20]
        ]

        calendar_data = []  # TODO: Implement calendar integration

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
            calendar_events=calendar_data,
            health_data=health_data
        )

        return {
            "success": True,
            "brief": brief,
            "stats": {
                "emails": len(emails),
                "urgent_emails": len([e for e in emails if e.is_urgent]),
                "tasks": len(tasks),
                "high_priority_tasks": len([t for t in tasks if t.priority >= 2])
            }
        }

    except Exception as e:
        logger.error(f"Error generating morning brief: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket connection for real-time updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            # Echo back (can be extended for client commands)
            await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Setup wizard endpoints
@app.get("/api/setup/status")
async def setup_status():
    """Check setup status"""
    return {
        "is_complete": settings.is_setup_complete,
        "has_email": settings.has_email_configured,
        "ai_provider": settings.ai_provider if settings.is_setup_complete else None
    }


@app.post("/api/setup/configure")
async def configure_setup(config: SetupConfig):
    """
    Save setup configuration
    In a real implementation, this would update the .env file
    """
    try:
        # This is a placeholder - in production, you'd securely update .env
        logger.info(f"Setup configuration received for {config.ai_provider}")

        # Validate AI credentials
        if config.ai_provider == "anthropic":
            # Test Anthropic API
            test_client = Anthropic(api_key=config.ai_api_key)
            test_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=10,
                messages=[{"role": "user", "content": "test"}]
            )
        elif config.ai_provider == "openai":
            # Test OpenAI API
            test_client = OpenAI(api_key=config.ai_api_key)
            test_client.chat.completions.create(
                model="gpt-4-turbo",
                max_tokens=10,
                messages=[{"role": "user", "content": "test"}]
            )

        return {
            "success": True,
            "message": "Configuration saved successfully",
            "next_step": "restart"
        }

    except Exception as e:
        logger.error(f"Setup configuration failed: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Configuration test failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
