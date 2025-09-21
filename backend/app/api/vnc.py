"""
VNC streaming API endpoints.
Provides secure token-based access to live browser sessions.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Dict, Any

from app.security.auth import get_current_user, AuthenticatedUser
from app.services.vnc_service import get_vnc_manager, VNCManager, VNCSession
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/runs/{run_id}/vnc/status")
async def get_vnc_status(
    run_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    Get VNC session status for a test run.
    
    Returns the current VNC session status, connection details,
    and availability for the specified test run.
    
    Args:
        run_id: Test run identifier
        current_user: Authenticated user
        vnc_manager: VNC service manager
        
    Returns:
        VNC status and connection information
    """
    try:
        # Get session for this run
        session = await vnc_manager.get_session(run_id)
        
        if not session:
            return {
                "available": False,
                "status": "no_session",
                "message": "No VNC session found for this run"
            }
        
        # Check if VNC server is running
        server_status = await vnc_manager.get_server_status(session)
        
        return {
            "available": True,
            "status": session.status,
            "vnc_port": session.vnc_port,
            "websocket_port": session.websocket_port,
            "server_running": server_status.get("running", False),
            "connection_url": f"ws://localhost:{session.websocket_port}/websockify",
            "session_id": session.session_id,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "expires_at": session.expires_at.isoformat() if session.expires_at else None
        }
        
    except Exception as e:
        logger.error("Failed to get VNC status", 
                    run_id=run_id, 
                    user_id=current_user.user_id, 
                    error=str(e))
        return {
            "available": False,
            "status": "error",
            "message": f"Failed to get VNC status: {str(e)}"
        }


async def create_vnc_session(
    run_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    Create a new VNC session for live browser viewing.
    
    Creates a secure VNC session that allows real-time viewing
    of browser automation during test execution.
    
    Args:
        run_id: Test run identifier
        current_user: Authenticated user
        vnc_manager: VNC service manager
        
    Returns:
        VNC session details including connection token
        
    Raises:
        HTTPException: If session creation fails
    """
    try:
        # TODO: Verify user has access to this run
        # This would typically check if the run belongs to user's tenant
        
        # Create VNC session
        session = await vnc_manager.create_session(run_id, current_user.user_id)
        
        # Start VNC server
        server_started = await vnc_manager.start_vnc_server(session)
        if not server_started:
            await vnc_manager.cleanup_session(session.token)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to start VNC server"
            )
        
        logger.info(f"VNC session created for run {run_id}", extra={
            "run_id": run_id,
            "user_id": current_user.user_id,
            "session_token": session.token[:8] + "..."
        })
        
        return {
            "success": True,
            "session": {
                "token": session.token,
                "run_id": session.run_id,
                "vnc_port": session.vnc_port,
                "websocket_port": session.websocket_port,
                "websocket_url": f"ws://localhost:{session.websocket_port}?token={session.token}",
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create VNC session for run {run_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"VNC session creation failed: {str(e)}"
        )


@router.get("/runs/{run_id}/vnc/session")
async def get_vnc_session(
    run_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    Get existing VNC session for a run.
    
    Retrieves connection details for an active VNC session
    if one exists for the specified run.
    
    Args:
        run_id: Test run identifier
        current_user: Authenticated user
        vnc_manager: VNC service manager
        
    Returns:
        VNC session details or null if no active session
    """
    try:
        # Get session by run ID
        session = await vnc_manager.get_session_by_run(run_id)
        
        if not session:
            return {
                "success": True,
                "session": None,
                "message": "No active VNC session for this run"
            }
        
        # TODO: Verify user has access to this session
        
        return {
            "success": True,
            "session": {
                "token": session.token,
                "run_id": session.run_id,
                "vnc_port": session.vnc_port,
                "websocket_port": session.websocket_port,
                "websocket_url": f"ws://localhost:{session.websocket_port}?token={session.token}",
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat(),
                "is_active": session.is_active
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get VNC session for run {run_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve VNC session: {str(e)}"
        )


@router.delete("/runs/{run_id}/vnc/session")
async def delete_vnc_session(
    run_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    Delete VNC session for a run.
    
    Terminates the VNC server and cleans up session resources
    for the specified run.
    
    Args:
        run_id: Test run identifier
        current_user: Authenticated user
        vnc_manager: VNC service manager
        
    Returns:
        Success confirmation
    """
    try:
        # Get session to verify it exists
        session = await vnc_manager.get_session_by_run(run_id)
        
        if not session:
            return {
                "success": True,
                "message": "No VNC session found for this run"
            }
        
        # TODO: Verify user has access to this session
        
        # Clean up session
        await vnc_manager.cleanup_session(session.token)
        
        logger.info(f"VNC session deleted for run {run_id}", extra={
            "run_id": run_id,
            "user_id": current_user.user_id,
            "session_token": session.token[:8] + "..."
        })
        
        return {
            "success": True,
            "message": "VNC session terminated successfully"
        }
        
    except Exception as e:
        logger.error(f"Failed to delete VNC session for run {run_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete VNC session: {str(e)}"
        )


@router.post("/vnc/cleanup-expired")
async def cleanup_expired_sessions(
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    Clean up expired VNC sessions.
    
    Administrative endpoint to clean up sessions that have
    exceeded their timeout period.
    
    Args:
        current_user: Authenticated user (must be admin)
        vnc_manager: VNC service manager
        
    Returns:
        Cleanup summary
    """
    try:
        # TODO: Add admin role check
        # if not current_user.is_admin:
        #     raise HTTPException(status_code=403, detail="Admin access required")
        
        initial_count = len(vnc_manager.sessions)
        await vnc_manager.cleanup_expired_sessions()
        final_count = len(vnc_manager.sessions)
        cleaned_count = initial_count - final_count
        
        logger.info(f"Cleaned up {cleaned_count} expired VNC sessions", extra={
            "user_id": current_user.user_id,
            "initial_sessions": initial_count,
            "final_sessions": final_count,
            "cleaned_sessions": cleaned_count
        })
        
        return {
            "success": True,
            "cleaned_sessions": cleaned_count,
            "active_sessions": final_count,
            "message": f"Cleaned up {cleaned_count} expired sessions"
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup expired VNC sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cleanup failed: {str(e)}"
        )


@router.get("/vnc/sessions")
async def list_active_sessions(
    current_user: AuthenticatedUser = Depends(get_current_user),
    vnc_manager: VNCManager = Depends(get_vnc_manager)
) -> Dict[str, Any]:
    """
    List active VNC sessions.
    
    Administrative endpoint to view all currently active
    VNC sessions in the system.
    
    Args:
        current_user: Authenticated user (must be admin)
        vnc_manager: VNC service manager
        
    Returns:
        List of active sessions
    """
    try:
        # TODO: Add admin role check
        # if not current_user.is_admin:
        #     raise HTTPException(status_code=403, detail="Admin access required")
        
        sessions = []
        for token, session in vnc_manager.sessions.items():
            sessions.append({
                "token": token[:8] + "...",  # Partial token for security
                "run_id": session.run_id,
                "vnc_port": session.vnc_port,
                "websocket_port": session.websocket_port,
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat(),
                "is_active": session.is_active
            })
        
        return {
            "success": True,
            "total_sessions": len(sessions),
            "sessions": sessions
        }
        
    except Exception as e:
        logger.error(f"Failed to list VNC sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list sessions: {str(e)}"
        )