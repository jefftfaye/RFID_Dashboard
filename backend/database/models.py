"""
Database models for Jarvis AI Assistant
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean,
    ForeignKey, JSON, Float, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class EmailSource(str, Enum):
    """Email source types"""
    GMAIL = "gmail"
    OUTLOOK = "outlook"
    FORWARD = "forward"
    MANUAL = "manual"


class EmailCategory(str, Enum):
    """Email categories for classification"""
    URGENT = "urgent"
    INVOICE = "invoice"
    RFQ = "rfq"
    MEETING = "meeting"
    PROJECT = "project"
    SPAM = "spam"
    NEWSLETTER = "newsletter"
    NORMAL = "normal"


class TaskStatus(str, Enum):
    """Task status types"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProjectStatus(str, Enum):
    """Project status types"""
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Email(Base):
    """Email message storage"""
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True)
    source = Column(SQLEnum(EmailSource), nullable=False)

    # Email metadata
    sender = Column(String, index=True)
    recipient = Column(String)
    subject = Column(String)
    received_at = Column(DateTime, index=True)

    # Content (limited for corporate emails)
    preview = Column(Text)  # First 500 chars
    full_content = Column(Text, nullable=True)  # Only for personal
    is_corporate = Column(Boolean, default=False)

    # Classification
    category = Column(SQLEnum(EmailCategory), index=True)
    is_urgent = Column(Boolean, default=False)
    confidence_score = Column(Float, default=0.0)

    # AI Processing
    ai_summary = Column(Text, nullable=True)
    extracted_action_items = Column(JSON, nullable=True)
    suggested_response = Column(Text, nullable=True)

    # Relationships
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    project = relationship("Project", back_populates="emails")

    # Status
    is_read = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class Project(Base):
    """Project management"""
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)

    # Status
    status = Column(SQLEnum(ProjectStatus), default=ProjectStatus.ACTIVE)

    # Dates
    start_date = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Metrics
    progress_percentage = Column(Float, default=0.0)
    estimated_hours = Column(Float, nullable=True)
    actual_hours = Column(Float, default=0.0)

    # Client/Business
    client_name = Column(String, nullable=True)
    budget = Column(Float, nullable=True)

    # Google Tasks Integration
    google_task_list_id = Column(String, nullable=True)

    # Relationships
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    emails = relationship("Email", back_populates="project")

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class Task(Base):
    """Task management"""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)

    # Status and Priority
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.TODO)
    priority = Column(Integer, default=0)  # 0=low, 1=medium, 2=high, 3=urgent

    # Dates
    due_date = Column(DateTime, nullable=True)
    scheduled_date = Column(DateTime, nullable=True)  # Smart scheduling based on health
    completed_at = Column(DateTime, nullable=True)

    # Time tracking
    estimated_minutes = Column(Integer, nullable=True)
    actual_minutes = Column(Integer, default=0)

    # Relationships
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    project = relationship("Project", back_populates="tasks")

    # Google Tasks Integration
    google_task_id = Column(String, nullable=True, unique=True)

    # Source tracking
    created_from_email_id = Column(Integer, ForeignKey("emails.id"), nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class HealthMetric(Base):
    """Health and recovery metrics (Whoop integration)"""
    __tablename__ = "health_metrics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, unique=True, index=True)

    # Whoop metrics
    recovery_score = Column(Float, nullable=True)  # 0-100
    hrv = Column(Float, nullable=True)
    resting_hr = Column(Integer, nullable=True)
    sleep_hours = Column(Float, nullable=True)
    sleep_quality = Column(Float, nullable=True)

    # Activity
    strain = Column(Float, nullable=True)
    calories_burned = Column(Integer, nullable=True)

    # Recommendations
    recommended_intensity = Column(String, nullable=True)  # low, moderate, high
    optimal_work_hours = Column(JSON, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class AutomationLog(Base):
    """Log of automated actions"""
    __tablename__ = "automation_logs"

    id = Column(Integer, primary_key=True, index=True)
    action_type = Column(String, nullable=False)  # email_draft, invoice_create, etc.

    # Context
    triggered_by = Column(String)  # email_id, schedule, manual
    description = Column(Text)

    # Result
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)

    # Output
    output_data = Column(JSON, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class Configuration(Base):
    """Store configuration settings"""
    __tablename__ = "configurations"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(Text)
    is_encrypted = Column(Boolean, default=False)
    description = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class EmailFilter(Base):
    """Custom email filtering rules"""
    __tablename__ = "email_filters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    enabled = Column(Boolean, default=True)

    # Matching criteria
    sender_pattern = Column(String, nullable=True)
    subject_pattern = Column(String, nullable=True)
    keywords = Column(JSON, nullable=True)

    # Actions
    category = Column(SQLEnum(EmailCategory))
    mark_urgent = Column(Boolean, default=False)
    auto_create_task = Column(Boolean, default=False)
    assign_to_project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)

    # Metadata
    priority = Column(Integer, default=0)  # Lower number = higher priority
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
