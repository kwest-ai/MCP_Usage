"""
Debug endpoints for testing API request parsing.
"""

from fastapi import APIRouter
from app.schemas.session import SessionTaskExecuteRequest

debug_router = APIRouter(prefix="/api/v1/debug", tags=["Debug"])

@debug_router.post("/tasks")
async def debug_task(
    task_data: SessionTaskExecuteRequest
):
    """Debug endpoint to see what we receive."""
    return {
        "received_task_data": str(task_data),
        "task": str(task_data.task),
        "task_type": task_data.task.task_type,
        "mcp_tool": task_data.task.mcp_tool,
        "mcp_args": task_data.task.mcp_args,
        "selector": task_data.task.selector,
        "value": task_data.task.value
    }