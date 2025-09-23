from fastapi import APIRouter, HTTPException
from app.services.exec_env import provision_exec_env, terminate_exec_env, get_exec_env_logs
from app.services.mcp_client import ping_mcp_server
from app.core.config import settings
from app.db.session import SessionLocal
from app.db import models
import asyncio

router = APIRouter(tags=["mcp_admin"])

@router.get("/mcp/status")
async def mcp_status():
    """Check status of SuperGateway MCP services"""
    try:
        # Check Playwright MCP service
        playwright_status = await ping_mcp_server(settings.PLAYWRIGHT_MCP_URL)
        
        # Check Appium MCP service (optional)
        appium_status = False
        try:
            appium_status = await ping_mcp_server(settings.APPIUM_MCP_URL)
        except Exception:
            pass  # Appium service might not be running
        
        return {
            "services": {
                "playwright": {
                    "url": settings.PLAYWRIGHT_MCP_URL,
                    "status": "healthy" if playwright_status else "unhealthy"
                },
                "appium": {
                    "url": settings.APPIUM_MCP_URL, 
                    "status": "healthy" if appium_status else "unhealthy"
                }
            },
            "overall_status": "healthy" if playwright_status else "degraded"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check MCP status: {e}")

@router.post("/mcp/test-provision")
async def test_provision():
    """Test provisioning of execution environment (legacy compatibility)"""
    try:
        env = provision_exec_env()
        
        # Test SuperGateway MCP services instead of bridge
        playwright_status = await ping_mcp_server(settings.PLAYWRIGHT_MCP_URL)
        appium_status = await ping_mcp_server(settings.APPIUM_MCP_URL)
        
        result = {
            "container_id": env.container_id,
            "address": env.address,
            "ports": {
                "vnc": env.vnc_port,
                "mcp_bridge": env.mcp_bridge_port  # Keep for compatibility
            },
            "mcp_status": {
                "playwright": playwright_status,
                "appium": appium_status
            },
            "vnc_url": f"http://localhost:{env.vnc_port}"
        }
        
        # Don't auto-cleanup for testing
        return result
        
    except Exception as e:
        raise HTTPException(500, f"Provisioning failed: {str(e)}")

@router.delete("/mcp/containers/{container_id}")
def cleanup_container(container_id: str):
    """Manually cleanup a container"""
    try:
        terminate_exec_env(container_id)
        return {"ok": True, "message": f"Container {container_id} terminated"}
    except Exception as e:
        raise HTTPException(500, f"Cleanup failed: {str(e)}")

@router.get("/mcp/containers/{container_id}/logs")
def get_container_logs(container_id: str, service: str = None):
    """Get logs from a container"""
    try:
        logs = get_exec_env_logs(container_id, service)
        return {"container_id": container_id, "service": service, "logs": logs}
    except Exception as e:
        raise HTTPException(500, f"Failed to get logs: {str(e)}")

@router.get("/mcp/exec-envs")
def list_exec_envs():
    """List all execution environments"""
    with SessionLocal() as db:
        envs = db.query(models.ExecEnv).all()
        return [
            {
                "id": env.id,
                "address": env.address,
                "vnc_port": env.vnc_port,
                "mcp_bridge_port": env.mcp_bridge_port,
                "state": env.state,
                "created_at": env.created_at,
                "heartbeat": env.heartbeat
            }
            for env in envs
        ]