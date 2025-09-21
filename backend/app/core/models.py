"""
SQLAlchemy database models for the QA test execution system.
These models correspond to the database schema specification.
"""

from sqlalchemy import (
    Column, String, Text, DateTime, Boolean, Integer, BigInteger,
    JSON, ARRAY, CheckConstraint, ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.core.db import Base


class TenantModel(Base):
    """Tenant table for multi-tenancy support."""
    __tablename__ = "tenants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    
    # Relationships
    projects = relationship("ProjectModel", back_populates="tenant", cascade="all, delete-orphan")


class ProjectModel(Base):
    """Project table for organizing tests."""
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(Text, nullable=False)
    
    # Relationships
    tenant = relationship("TenantModel", back_populates="projects")
    test_specs = relationship("TestSpecModel", back_populates="project", cascade="all, delete-orphan")


class TestSpecModel(Base):
    """Test specification table."""
    __tablename__ = "test_specs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name = Column(Text, nullable=False)
    mode = Column(String(50), nullable=False)
    plan_json = Column(JSON, nullable=False)
    tags = Column(ARRAY(Text), default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Constraints
    __table_args__ = (
        CheckConstraint("mode IN ('manual', 'scenario', 'compiled')", name="check_test_mode"),
    )
    
    # Relationships
    project = relationship("ProjectModel", back_populates="test_specs")
    runs = relationship("RunModel", back_populates="test_spec", cascade="all, delete-orphan")


class RunModel(Base):
    """Test run table."""
    __tablename__ = "runs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(UUID(as_uuid=True), ForeignKey("test_specs.id"), nullable=False)
    status = Column(String(50), nullable=False)
    browser_matrix = Column(JSON, nullable=False)
    env_json = Column(JSON, nullable=False)
    enable_vnc = Column(Boolean, nullable=False, default=False)
    created_by = Column(String(255), nullable=False)
    job_id = Column(String(255), nullable=True)
    started_at = Column(DateTime(timezone=True))
    ended_at = Column(DateTime(timezone=True))
    error = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'running', 'passed', 'failed', 'canceled')", name="check_run_status"),
        Index("idx_runs_status", "status"),
    )
    
    # Relationships
    test_spec = relationship("TestSpecModel", back_populates="runs")
    artifacts = relationship("RunArtifactModel", back_populates="run", cascade="all, delete-orphan")
    run_audit_events = relationship("RunAuditEventModel", back_populates="run", cascade="all, delete-orphan")


class RunArtifactModel(Base):
    """Run artifacts table for storing test execution artifacts."""
    __tablename__ = "run_artifacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False)
    kind = Column(String(50), nullable=False)
    uri = Column(Text, nullable=False)
    sha256 = Column(String(64), nullable=False)
    size_bytes = Column(BigInteger)
    step_index = Column(Integer)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Constraints
    __table_args__ = (
        CheckConstraint("kind IN ('screenshot', 'trace', 'har', 'aria', 'pdf', 'log')", name="check_artifact_kind"),
        Index("idx_artifacts_run", "run_id"),
    )
    
    # Relationships
    run = relationship("RunModel", back_populates="artifacts")


class RunAuditEventModel(Base):
    """Audit events table for complete execution traceability."""
    __tablename__ = "run_audit_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id"), nullable=False)
    kind = Column(Text, nullable=False)
    payload = Column(JSON, nullable=False)
    ts = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Constraints
    __table_args__ = (
        Index("idx_run_audit_run_ts", "run_id", "ts"),
    )
    
    # Relationships
    run = relationship("RunModel", back_populates="run_audit_events")


class TestSessionModel(Base):
    """Test session table for live VNC-based test execution."""
    __tablename__ = "test_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default='stopped')
    vnc_host = Column(String(255), nullable=True)
    vnc_port = Column(Integer, nullable=True)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    started_at = Column(DateTime(timezone=True))
    ended_at = Column(DateTime(timezone=True))
    
    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('stopped', 'starting', 'active', 'stopping', 'error')", name="check_session_status"),
        Index("idx_sessions_status", "status"),
        Index("idx_sessions_project", "project_id"),
    )
    
    # Relationships
    project = relationship("ProjectModel")
    tasks = relationship("SessionTaskModel", back_populates="session", cascade="all, delete-orphan")


class SessionTaskModel(Base):
    """Tasks for execution within a test session."""
    __tablename__ = "session_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("test_sessions.id"), nullable=False)
    
    # Traditional task fields (for backward compatibility)
    task_type = Column(String(50), nullable=True)  # 'click', 'type', 'navigate', 'wait', etc.
    selector = Column(Text, nullable=True)  # CSS selector for element
    value = Column(Text, nullable=True)  # Text to type, URL to navigate, etc.
    
    # MCP tool fields
    mcp_tool = Column(String(100), nullable=True)  # MCP tool name
    mcp_args = Column(JSON, nullable=True)  # MCP tool arguments
    result = Column(JSON, nullable=True)  # Execution result
    
    # Status and metadata
    status = Column(String(50), nullable=False, default='pending')
    error_message = Column(Text, nullable=True)
    order_index = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    executed_at = Column(DateTime(timezone=True))
    
    # Constraints
    __table_args__ = (
        # Either traditional task_type OR MCP tool must be specified
        CheckConstraint(
            "(task_type IN ('click', 'type', 'navigate', 'wait', 'screenshot', 'scroll') AND mcp_tool IS NULL) OR (task_type IS NULL AND mcp_tool IS NOT NULL)",
            name="check_task_type_or_mcp"
        ),
        CheckConstraint("status IN ('pending', 'running', 'completed', 'failed')", name="check_task_status"),
        Index("idx_session_tasks_session", "session_id"),
        Index("idx_session_tasks_order", "session_id", "order_index"),
    )
    
    # Relationships
    session = relationship("TestSessionModel", back_populates="tasks")