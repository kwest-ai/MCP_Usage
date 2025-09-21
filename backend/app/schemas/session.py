"""
Pydantic schemas for test session management.
"""

from datetime import datetime
from typing import Optional, List, Literal, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field


class SessionTaskCreate(BaseModel):
    """Schema for creating a new task in a session."""
    # Support both simple task types and MCP tools
    task_type: Optional[Literal['click', 'type', 'navigate', 'wait', 'screenshot', 'scroll']] = None
    selector: Optional[str] = None  # CSS selector for element interactions
    value: Optional[str] = None  # Text to type, URL to navigate to, wait time, etc.
    
    # MCP Tool support
    mcp_tool: Optional[str] = None  # MCP tool name (navigate, clickByRole, fillByRole, etc.)
    mcp_args: Optional[Dict[str, Any]] = None  # MCP tool arguments


class SessionTaskResponse(BaseModel):
    """Schema for task response."""
    id: UUID
    session_id: UUID
    task_type: Optional[str]
    selector: Optional[str]
    value: Optional[str]
    # MCP fields
    mcp_tool: Optional[str]
    mcp_args: Optional[Dict[str, Any]]
    status: str
    error_message: Optional[str]
    order_index: int
    created_at: datetime
    executed_at: Optional[datetime]
    # Execution results
    result: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class TestSessionCreate(BaseModel):
    """Schema for creating a new test session."""
    name: str = Field(..., min_length=1, max_length=255)
    url: str = Field(..., min_length=1)
    project_id: UUID


class TestSessionResponse(BaseModel):
    """Schema for test session response."""
    id: UUID
    project_id: UUID
    name: str
    url: str
    status: str
    vnc_host: Optional[str]
    vnc_port: Optional[int]
    created_by: str
    created_at: datetime
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    tasks: List[SessionTaskResponse] = []

    class Config:
        from_attributes = True


class SessionStartRequest(BaseModel):
    """Schema for starting a test session."""
    session_id: UUID


class SessionTaskExecuteRequest(BaseModel):
    """Schema for adding and executing a task in a session."""
    session_id: UUID
    task: SessionTaskCreate


class SessionStatusResponse(BaseModel):
    """Schema for session status response."""
    session_id: UUID
    status: str
    vnc_url: Optional[str] = None
    active_tasks: int
    total_tasks: int
    last_activity: Optional[datetime]