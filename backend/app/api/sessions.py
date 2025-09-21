"""
API endpoints for test session management.
Handles creating, starting, stopping, and managing live VNC test sessions.
"""

from datetime import datetime
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from rq import Queue
import logging

from app.core.db import get_db
from app.core.models import TestSessionModel, SessionTaskModel, ProjectModel
from app.schemas.session import (
    TestSessionCreate, TestSessionResponse, SessionStartRequest,
    SessionTaskExecuteRequest, SessionStatusResponse, SessionTaskResponse
)
from app.jobs.queue import get_redis_connection
from app.jobs.tasks import start_vnc_session, stop_vnc_session, execute_session_task

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"])


@router.post("/", response_model=TestSessionResponse)
async def create_session(
    session_data: TestSessionCreate,
    db: Session = Depends(get_db)
):
    """Create a new test session."""
    
    # Verify project exists
    project = db.query(ProjectModel).filter(ProjectModel.id == session_data.project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Create session
    session = TestSessionModel(
        project_id=session_data.project_id,
        name=session_data.name,
        url=session_data.url,
        created_by="system",  # TODO: Get from auth context
        status="stopped"
    )
    
    db.add(session)
    db.commit()
    db.refresh(session)
    
    return session


@router.get("/", response_model=List[TestSessionResponse])
async def list_sessions(
    project_id: UUID = None,
    status: str = None,
    db: Session = Depends(get_db)
):
    """List test sessions with optional filtering."""
    
    query = db.query(TestSessionModel)
    
    if project_id:
        query = query.filter(TestSessionModel.project_id == project_id)
    
    if status:
        query = query.filter(TestSessionModel.status == status)
    
    sessions = query.order_by(TestSessionModel.created_at.desc()).all()
    return sessions


@router.get("/{session_id}", response_model=TestSessionResponse)
async def get_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Get a specific test session with its tasks."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    return session


@router.post("/{session_id}/start")
async def start_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Start a test session and initialize VNC browser."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if session.status in ["starting", "active"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session is already {session.status}"
        )
    
    # Update session status
    session.status = "starting"
    session.started_at = datetime.utcnow()
    db.commit()
    
    # Queue VNC session start job
    redis_client = get_redis_connection()
    queue = Queue('vnc_jobs', connection=redis_client)
    job = queue.enqueue(start_vnc_session, str(session_id), session.url)
    
    return {
        "message": "Session start initiated",
        "session_id": session_id,
        "job_id": job.id,
        "status": "starting"
    }


@router.post("/{session_id}/stop")
async def stop_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Stop a test session and clean up VNC resources."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if session.status in ["stopped", "stopping"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session is already {session.status}"
        )
    
    # Update session status
    session.status = "stopping"
    session.ended_at = datetime.utcnow()
    db.commit()
    
    # Queue VNC session stop job
    redis_client = get_redis_connection()
    queue = Queue('vnc_jobs', connection=redis_client)
    job = queue.enqueue(stop_vnc_session, str(session_id))
    
    return {
        "message": "Session stop initiated",
        "session_id": session_id,
        "job_id": job.id,
        "status": "stopping"
    }


@router.post("/{session_id}/tasks", response_model=SessionTaskResponse)
async def add_task(
    session_id: UUID,
    task_data: SessionTaskExecuteRequest,
    db: Session = Depends(get_db)
):
    """Add a new task to a session and queue it for execution."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot add tasks to session with status: {session.status}"
        )
    
    # Get next order index
    max_order = db.query(func.max(SessionTaskModel.order_index)).filter(
        SessionTaskModel.session_id == session_id
    ).scalar() or 0
    
    # Extract task data - handle both traditional and MCP tasks
    task_type = task_data.task.task_type
    mcp_tool = task_data.task.mcp_tool
    mcp_args = task_data.task.mcp_args
    
    # Ensure we have either task_type OR mcp_tool to satisfy database constraint
    if not task_type and not mcp_tool:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either task_type or mcp_tool must be provided"
        )
    
    # Create task
    task = SessionTaskModel(
        session_id=session_id,
        task_type=task_type,
        selector=task_data.task.selector,
        value=task_data.task.value,
        mcp_tool=mcp_tool,
        mcp_args=mcp_args,
        status="pending",
        order_index=max_order + 1
    )
    
    db.add(task)
    db.commit()
    db.refresh(task)
    
    # Queue task for execution
    redis_client = get_redis_connection()
    queue = Queue('vnc_jobs', connection=redis_client)
    job = queue.enqueue(execute_session_task, str(session_id), str(task.id))
    
    return task


@router.get("/{session_id}/status", response_model=SessionStatusResponse)
async def get_session_status(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Get real-time status of a test session."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Count tasks
    total_tasks = db.query(SessionTaskModel).filter(SessionTaskModel.session_id == session_id).count()
    active_tasks = db.query(SessionTaskModel).filter(
        and_(
            SessionTaskModel.session_id == session_id,
            SessionTaskModel.status.in_(["pending", "running"])
        )
    ).count()
    
    # Get VNC URL if session is active
    vnc_url = None
    if session.status == "active" and session.vnc_host and session.vnc_port:
        vnc_url = f"vnc://{session.vnc_host}:{session.vnc_port}"
    
    # Get last activity
    last_task = db.query(SessionTaskModel).filter(
        SessionTaskModel.session_id == session_id
    ).order_by(SessionTaskModel.executed_at.desc().nullslast()).first()
    
    last_activity = None
    if last_task and last_task.executed_at:
        last_activity = last_task.executed_at
    elif session.started_at:
        last_activity = session.started_at
    
    return SessionStatusResponse(
        session_id=session_id,
        status=session.status,
        vnc_url=vnc_url,
        active_tasks=active_tasks,
        total_tasks=total_tasks,
        last_activity=last_activity
    )


@router.get("/{session_id}/tasks", response_model=List[SessionTaskResponse])
async def get_session_tasks(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Get all tasks for a session."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    tasks = db.query(SessionTaskModel).filter(
        SessionTaskModel.session_id == session_id
    ).order_by(SessionTaskModel.order_index).all()
    
    return tasks


@router.delete("/{session_id}")
async def delete_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Delete a test session and all its tasks."""
    
    session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if session.status in ["starting", "active", "stopping"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete active session. Stop it first."
        )
    
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted successfully"}