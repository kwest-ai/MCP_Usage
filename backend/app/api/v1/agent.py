from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.agent_orchestrator import run_instruction
from app.services.mcp_client import get_mcp_client_for_service


router = APIRouter(prefix="/agent", tags=["agent"])


class RunRequest(BaseModel):
    instruction: str


@router.post("/run")
async def agent_run(req: RunRequest):
    if not req.instruction or not req.instruction.strip():
        raise HTTPException(status_code=400, detail="instruction is required")
    try:
        payload = await run_instruction(req.instruction.strip())
        return payload
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tools")
async def list_mcp_tools():
    """Debug endpoint to list available MCP tools and their schemas"""
    client = get_mcp_client_for_service("playwright")
    try:
        await client.initialize()
        tools = await client.list_tools()
        return {"tools": tools}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()
