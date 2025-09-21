"""
MCP Session Management API endpoints.
Handles creating and managing MCP-enabled test sessions with tasks.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from rq import Queue
import logging

from app.core.db import get_db
from app.jobs.queue import get_redis_connection
from app.jobs.tasks import execute_mcp_session

# Import for raw SQL queries
from sqlalchemy import text
import json
import uuid

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/mcp-sessions", tags=["MCP Sessions"])

router = APIRouter(prefix="/api/v1/mcp-sessions", tags=["MCP Sessions"])


# Pydantic schemas specific to MCP sessions
from pydantic import BaseModel, Field


class MCPSessionCreate(BaseModel):
    """Schema for creating an MCP session."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_mcp: bool = True


class MCPSessionResponse(BaseModel):
    """Schema for MCP session response."""
    id: UUID
    title: str
    description: Optional[str]
    status: str
    is_mcp: bool
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    tasks: List[Dict[str, Any]] = []

    class Config:
        from_attributes = True


class MCPTaskCreate(BaseModel):
    """Schema for creating MCP tasks."""
    mcp_tool: str
    mcp_args: Dict[str, Any]


class MCPTaskResponse(BaseModel):
    """Schema for MCP task response."""
    id: UUID
    session_id: UUID
    mcp_tool: str
    mcp_args: Dict[str, Any]
    status: str
    order: int
    result: Optional[Dict[str, Any]]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]

    class Config:
        from_attributes = True


@router.post("/", response_model=Dict[str, str])
async def create_mcp_session(
    session_data: MCPSessionCreate,
    db: Session = Depends(get_db)
):
    """Create a new MCP session."""
    
    # Generate session ID
    session_id = str(uuid.uuid4())
    
    # Insert session using raw SQL
    query = text("""
        INSERT INTO test_sessions (id, title, description, status, is_mcp, created_at, updated_at)
        VALUES (:id, :title, :description, :status, :is_mcp, NOW(), NOW())
    """)
    
    db.execute(query, {
        "id": session_id,
        "title": session_data.title,
        "description": session_data.description,
        "status": "pending",
        "is_mcp": session_data.is_mcp
    })
    db.commit()
    
    logger.info(f"Created MCP session {session_id}")
    
    return {"id": session_id}


@router.get("/{session_id}", response_model=MCPSessionResponse)
async def get_mcp_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Get MCP session details with tasks."""
    
    # Get session using raw SQL
    session_query = text("""
        SELECT id, title, description, status, is_mcp, created_at, started_at, completed_at
        FROM test_sessions 
        WHERE id = :session_id AND is_mcp = true
    """)
    
    session_result = db.execute(session_query, {"session_id": str(session_id)}).fetchone()
    if not session_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Get tasks for this session
    tasks_query = text("""
        SELECT id, session_id, mcp_tool, mcp_args, status, "order", 
               result, created_at, started_at, completed_at, error_message
        FROM session_tasks 
        WHERE session_id = :session_id 
        ORDER BY "order"
    """)
    
    tasks_result = db.execute(tasks_query, {"session_id": str(session_id)}).fetchall()
    
    # Convert tasks to dict format
    tasks = []
    for task in tasks_result:
        # Parse JSON fields safely
        mcp_args = task.mcp_args
        if isinstance(mcp_args, str):
            mcp_args = json.loads(mcp_args)
        elif mcp_args is None:
            mcp_args = {}
            
        result = task.result
        if isinstance(result, str):
            result = json.loads(result)
        elif result is None:
            result = None
            
        task_dict = {
            "id": str(task.id),
            "session_id": str(task.session_id),
            "mcp_tool": task.mcp_tool,
            "mcp_args": mcp_args,
            "status": task.status,
            "order": task.order,
            "result": result,
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at,
            "error_message": task.error_message
        }
        tasks.append(task_dict)
    
    return MCPSessionResponse(
        id=session_result.id,
        title=session_result.title,
        description=session_result.description,
        status=session_result.status,
        is_mcp=session_result.is_mcp,
        created_at=session_result.created_at,
        started_at=session_result.started_at,
        completed_at=session_result.completed_at,
        tasks=tasks
    )


@router.post("/{session_id}/tasks", response_model=Dict[str, str])
async def add_mcp_task(
    session_id: UUID,
    task_data: MCPTaskCreate,
    db: Session = Depends(get_db)
):
    """Add a task to an MCP session."""
    
    # Verify session exists
    session_query = text("""
        SELECT id FROM test_sessions 
        WHERE id = :session_id AND is_mcp = true
    """)
    
    session_result = db.execute(session_query, {"session_id": str(session_id)}).fetchone()
    if not session_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Get next order number
    order_query = text("""
        SELECT COALESCE(MAX("order"), 0) + 1 as next_order
        FROM session_tasks 
        WHERE session_id = :session_id
    """)
    
    next_order = db.execute(order_query, {"session_id": str(session_id)}).scalar()
    
    # Generate task ID
    task_id = str(uuid.uuid4())
    
    # Create task
    task_query = text("""
        INSERT INTO session_tasks (id, session_id, mcp_tool, mcp_args, status, "order", created_at, updated_at)
        VALUES (:id, :session_id, :mcp_tool, :mcp_args, :status, :order, NOW(), NOW())
    """)
    
    db.execute(task_query, {
        "id": task_id,
        "session_id": str(session_id),
        "mcp_tool": task_data.mcp_tool,
        "mcp_args": json.dumps(task_data.mcp_args),
        "status": "pending",
        "order": next_order
    })
    db.commit()
    
    logger.info(f"Added MCP task {task_id} to session {session_id}")
    
    return {"id": task_id}


@router.post("/{session_id}/execute", response_model=Dict[str, str])
async def execute_mcp_session(
    session_id: UUID,
    db: Session = Depends(get_db)
):
    """Execute all tasks in an MCP session."""
    
    # Verify session exists
    session_query = text("""
        SELECT id, status FROM test_sessions 
        WHERE id = :session_id AND is_mcp = true
    """)
    
    session_result = db.execute(session_query, {"session_id": str(session_id)}).fetchone()
    if not session_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    if session_result.status in ["running", "completed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session is already {session_result.status}"
        )
    
    # Update session status to running
    update_query = text("""
        UPDATE test_sessions 
        SET status = 'running', started_at = NOW(), updated_at = NOW()
        WHERE id = :session_id
    """)
    
    db.execute(update_query, {"session_id": str(session_id)})
    db.commit()
    
    # Queue background job for execution
    redis_conn = get_redis_connection()
    queue = Queue('default', connection=redis_conn)
    
    job = queue.enqueue(
        execute_mcp_session,
        str(session_id),
        job_timeout="30m",
        job_id=f"mcp_session_{session_id}"
    )
    
    logger.info(f"Queued MCP session execution {session_id}, job: {job.id}")
    
    return {"job_id": job.id, "session_id": str(session_id)}