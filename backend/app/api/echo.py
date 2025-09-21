"""
Simple echo endpoint for testing request parsing
"""

from fastapi import APIRouter
from app.schemas.session import SessionTaskExecuteRequest
import json

echo_router = APIRouter(prefix="/api/v1/echo", tags=["Echo"])

@echo_router.post("/task")
async def echo_task(task_data: SessionTaskExecuteRequest):
    """Echo back exactly what we receive for debugging."""
    return {
        "raw_task_data": str(task_data),
        "session_id": str(task_data.session_id),
        "task_object": str(task_data.task),
        "task_type": task_data.task.task_type,
        "selector": task_data.task.selector, 
        "value": task_data.task.value,
        "mcp_tool": task_data.task.mcp_tool,
        "mcp_args": task_data.task.mcp_args,
        "getattr_mcp_tool": getattr(task_data.task, 'mcp_tool', 'MISSING'),
        "getattr_mcp_args": getattr(task_data.task, 'mcp_args', 'MISSING'),
    }