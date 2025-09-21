"""
VNC token management for secure live browser viewing.
Provides short-lived tokens for WebSocket VNC connections.
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel

from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)


class VNCTokenPayload(BaseModel):
    """VNC token payload structure."""
    sub: str = "viewer"  # Subject (always viewer for VNC)
    run_id: str  # Test run ID
    mode: str = "view"  # Access mode (view-only by default)
    exp: int  # Expiration timestamp
    iat: int  # Issued at timestamp


class VNCTokenManager:
    """Manager for VNC access tokens."""
    
    def __init__(self):
        self.settings = get_settings()
    
    def create_vnc_token(
        self,
        run_id: str,
        mode: str = "view",
        ttl_seconds: Optional[int] = None
    ) -> tuple[str, datetime]:
        """
        Create a short-lived VNC access token.
        
        Args:
            run_id: Test run ID for VNC access
            mode: Access mode ('view' or 'control')
            ttl_seconds: Token TTL in seconds (defaults to config value)
            
        Returns:
            Tuple of (token_string, expiration_datetime)
        """
        if ttl_seconds is None:
            ttl_seconds = self.settings.vnc_session_ttl_seconds
        
        now = datetime.utcnow()
        expires_at = now + timedelta(seconds=ttl_seconds)
        
        payload = VNCTokenPayload(
            run_id=run_id,
            mode=mode,
            exp=int(expires_at.timestamp()),
            iat=int(now.timestamp())
        )
        
        token = jwt.encode(
            payload.dict(),
            self.settings.vnc_token_secret,
            algorithm="HS256"
        )
        
        logger.info("VNC token created",
                   run_id=run_id,
                   mode=mode,
                   expires_at=expires_at.isoformat(),
                   ttl_seconds=ttl_seconds)
        
        return token, expires_at
    
    def validate_vnc_token(self, token: str) -> VNCTokenPayload:
        """
        Validate a VNC access token.
        
        Args:
            token: VNC token string
            
        Returns:
            VNCTokenPayload with validated claims
            
        Raises:
            jwt.InvalidTokenError: If token is invalid
        """
        try:
            payload_dict = jwt.decode(
                token,
                self.settings.vnc_token_secret,
                algorithms=["HS256"],
                options={
                    "verify_exp": True,
                    "require": ["run_id", "mode", "exp", "iat"]
                }
            )
            
            payload = VNCTokenPayload(**payload_dict)
            
            logger.debug("VNC token validated",
                        run_id=payload.run_id,
                        mode=payload.mode)
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("VNC token expired")
            raise
        except jwt.InvalidTokenError as e:
            logger.warning("Invalid VNC token", error=str(e))
            raise
    
    def get_websocket_url(self, run_id: str) -> str:
        """
        Get the WebSocket URL for VNC proxy connection.
        
        Args:
            run_id: Test run ID
            
        Returns:
            WebSocket URL with placeholder for token
        """
        base_url = self.settings.vnc_ws_proxy_url
        return f"{base_url}?run_id={run_id}&token={{token}}"


# Global token manager instance
_vnc_token_manager: Optional[VNCTokenManager] = None


def get_vnc_token_manager() -> VNCTokenManager:
    """Get VNC token manager singleton."""
    global _vnc_token_manager
    if _vnc_token_manager is None:
        _vnc_token_manager = VNCTokenManager()
    return _vnc_token_manager


def create_vnc_access_token(
    run_id: str,
    mode: str = "view",
    ttl_seconds: Optional[int] = None
) -> dict:
    """
    Create a VNC access token and return complete access information.
    
    Args:
        run_id: Test run ID
        mode: Access mode
        ttl_seconds: Token TTL in seconds
        
    Returns:
        Dictionary with token, URL, and expiration information
    """
    manager = get_vnc_token_manager()
    token, expires_at = manager.create_vnc_token(run_id, mode, ttl_seconds)
    ws_url = manager.get_websocket_url(run_id).format(token=token)
    
    return {
        "token": token,
        "ws_url": ws_url,
        "expires_at": expires_at,
        "run_id": run_id,
        "mode": mode
    }


def validate_vnc_token(token: str) -> VNCTokenPayload:
    """
    Validate a VNC token.
    
    Args:
        token: VNC token string
        
    Returns:
        VNCTokenPayload with validated claims
    """
    manager = get_vnc_token_manager()
    return manager.validate_vnc_token(token)