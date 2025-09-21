"""
VNC service for managing browser streaming during test execution.
Provides secure token-based access to VNC sessions.
"""

import asyncio
import secrets
import time
import subprocess
import os
import signal
from typing import Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

try:
    import websockets
    from websockets.server import WebSocketServerProtocol
except ImportError:
    websockets = None
    WebSocketServerProtocol = None

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.chrome.service import Service as ChromeService
except ImportError:
    webdriver = None
    ChromeOptions = None
    ChromeService = None

from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)


@dataclass
class VNCSession:
    """VNC session metadata"""
    run_id: str
    token: str
    vnc_port: int
    websocket_port: int
    display: str
    created_at: datetime
    expires_at: datetime
    xvfb_pid: Optional[int] = None
    vnc_pid: Optional[int] = None
    browser_pid: Optional[int] = None
    is_active: bool = False
    browser_driver: Optional[Any] = None


class VNCManager:
    """
    Manages VNC sessions for test execution streaming.
    
    Provides secure token-based access to browser automation sessions
    via WebSocket proxy to VNC servers.
    """
    
    def __init__(self):
        self.sessions: Dict[str, VNCSession] = {}
        self.run_sessions: Dict[str, str] = {}  # run_id -> token mapping
        settings = get_settings()
        self.base_vnc_port = 5900  # Default VNC port base
        self.base_ws_port = 6900   # Default WebSocket port base
        self.session_timeout = timedelta(seconds=settings.vnc_session_ttl_seconds)
        
    async def create_session(self, run_id: str, user_id: str) -> VNCSession:
        """
        Create a new VNC session for a test run with real browser automation.
        
        Args:
            run_id: Test run identifier
            user_id: User identifier for access control
            
        Returns:
            VNCSession with connection details
            
        Raises:
            RuntimeError: If VNC session creation fails
        """
        try:
            # Clean up any existing session for this run
            await self.cleanup_run_session(run_id)
            
            # Generate secure token
            token = secrets.token_urlsafe(32)
            
            # Find available ports and display
            vnc_port = await self._find_available_port(self.base_vnc_port)
            ws_port = await self._find_available_port(self.base_ws_port)
            display_num = await self._find_available_display()
            display = f":{display_num}"
            
            # Create session metadata
            session = VNCSession(
                run_id=run_id,
                token=token,
                vnc_port=vnc_port,
                websocket_port=ws_port,
                display=display,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + self.session_timeout
            )
            
            # Start VNC infrastructure
            success = await self.start_vnc_server(session)
            if not success:
                raise RuntimeError("Failed to start VNC server")
            
            # Start browser automation
            await self.start_browser(session)
            
            # Store session
            self.sessions[token] = session
            self.run_sessions[run_id] = token
            
            logger.info(f"Created VNC session with browser for run {run_id}", extra={
                "run_id": run_id,
                "user_id": user_id,
                "display": display,
                "vnc_port": vnc_port,
                "ws_port": ws_port,
                "token": token[:8] + "..."
            })
            
            return session
            
        except Exception as e:
            logger.error(f"Failed to create VNC session for run {run_id}: {e}")
            # Clean up on failure
            if 'session' in locals():
                await self.cleanup_session(token)
            raise RuntimeError(f"VNC session creation failed: {e}")
    
    async def get_session(self, token: str) -> Optional[VNCSession]:
        """
        Get VNC session by token.
        
        Args:
            token: Session token
            
        Returns:
            VNCSession if valid and not expired, None otherwise
        """
        session = self.sessions.get(token)
        if not session:
            return None
            
        # Check expiration
        if datetime.utcnow() > session.expires_at:
            await self.cleanup_session(token)
            return None
            
        return session
    
    async def get_session_by_run(self, run_id: str) -> Optional[VNCSession]:
        """
        Get VNC session by run ID.
        
        Args:
            run_id: Test run identifier
            
        Returns:
            VNCSession if exists and valid, None otherwise
        """
        token = self.run_sessions.get(run_id)
        if not token:
            return None
            
        return await self.get_session(token)
    
    async def start_vnc_server(self, session: VNCSession) -> bool:
        """
        Start VNC server infrastructure for the session.
        
        Args:
            session: VNC session to start server for
            
        Returns:
            True if server started successfully
        """
        try:
            # Start Xvfb (virtual X server)
            xvfb_cmd = [
                "Xvfb", session.display, 
                "-screen", "0", "1280x720x24",
                "-ac", "+extension", "GLX",
                "-nolisten", "tcp",
                "-dpi", "96"
            ]
            
            logger.info(f"Starting Xvfb for session {session.token[:8]} on display {session.display}...")
            xvfb_process = await asyncio.create_subprocess_exec(
                *xvfb_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            session.xvfb_pid = xvfb_process.pid
            
            # Wait for Xvfb to start
            await asyncio.sleep(3)
            
            # Start window manager (fluxbox)
            env = os.environ.copy()
            env['DISPLAY'] = session.display
            
            fluxbox_process = await asyncio.create_subprocess_exec(
                "fluxbox",
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Wait for window manager
            await asyncio.sleep(2)
            
            # Start VNC server (x11vnc)
            vnc_cmd = [
                "x11vnc",
                "-display", session.display,
                "-rfbport", str(session.vnc_port),
                "-nopw",  # No password (secured by token)
                "-shared",
                "-forever",
                "-noxdamage",
                "-many",
                "-bg"
            ]
            
            logger.info(f"Starting VNC server on port {session.vnc_port}...")
            vnc_process = await asyncio.create_subprocess_exec(
                *vnc_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            session.vnc_pid = vnc_process.pid
            
            # Wait for VNC server to start
            await asyncio.sleep(2)
            
            # Start WebSocket proxy
            if websockets:
                await self._start_websocket_proxy(session)
            
            session.is_active = True
            
            logger.info(f"VNC infrastructure started for session {session.token[:8]}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start VNC server: {e}")
            return False
    
    async def start_browser(self, session: VNCSession) -> bool:
        """
        Start a real browser in the VNC session.
        
        Args:
            session: VNC session to start browser in
            
        Returns:
            True if browser started successfully
        """
        try:
            if not webdriver or not ChromeOptions:
                logger.warning("Selenium not available, cannot start browser")
                return False
            
            # Set up Chrome options for VNC display
            chrome_options = ChromeOptions()
            chrome_options.add_argument(f"--display={session.display}")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1280,720")
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--disable-features=VizDisplayCompositor")
            
            # Set environment for browser
            env = os.environ.copy()
            env['DISPLAY'] = session.display
            
            # Start browser in the background
            def start_browser_sync():
                try:
                    service = ChromeService() if ChromeService else None
                    driver = webdriver.Chrome(
                        service=service,
                        options=chrome_options
                    )
                    
                    # Navigate to a default page
                    driver.get("about:blank")
                    
                    return driver
                except Exception as e:
                    logger.error(f"Failed to start Chrome browser: {e}")
                    return None
            
            # Run browser startup in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            driver = await loop.run_in_executor(None, start_browser_sync)
            
            if driver:
                session.browser_driver = driver
                logger.info(f"Browser started successfully for session {session.token[:8]}")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            return False
    
    async def get_browser_driver(self, run_id: str):
        """
        Get the browser driver for a run session.
        
        Args:
            run_id: Test run identifier
            
        Returns:
            WebDriver instance if available
        """
        session = await self.get_session_by_run(run_id)
        if session and session.browser_driver:
            return session.browser_driver
        return None
    
    async def _start_websocket_proxy(self, session: VNCSession):
        """
        Start WebSocket proxy for VNC session.
        
        Args:
            session: VNC session to proxy
        """
        if not websockets:
            logger.warning("WebSockets not available, skipping proxy")
            return
            
        async def proxy_handler(websocket, path: str):
            """Handle WebSocket connections to VNC proxy"""
            try:
                # Validate token from query params or headers
                token = None
                if "token=" in path:
                    token = path.split("token=")[1].split("&")[0]
                
                if not token or token != session.token:
                    await websocket.close(code=4001, reason="Invalid token")
                    return
                
                # Connect to VNC server
                vnc_reader, vnc_writer = await asyncio.open_connection(
                    "localhost", session.vnc_port
                )
                
                # Proxy data between WebSocket and VNC
                async def ws_to_vnc():
                    async for message in websocket:
                        if isinstance(message, bytes):
                            vnc_writer.write(message)
                            await vnc_writer.drain()
                
                async def vnc_to_ws():
                    while True:
                        data = await vnc_reader.read(4096)
                        if not data:
                            break
                        await websocket.send(data)
                
                # Run proxy tasks
                await asyncio.gather(
                    ws_to_vnc(),
                    vnc_to_ws(),
                    return_exceptions=True
                )
                
            except Exception as e:
                logger.error(f"WebSocket proxy error: {e}")
            finally:
                try:
                    vnc_writer.close()
                    await vnc_writer.wait_closed()
                except:
                    pass
        
        # Start WebSocket server
        try:
            server = await websockets.serve(
                proxy_handler,
                "localhost",
                session.websocket_port
            )
            logger.info(f"WebSocket proxy started on port {session.websocket_port}")
            
        except Exception as e:
            logger.error(f"Failed to start WebSocket proxy: {e}")
    
    async def cleanup_session(self, token: str):
        """
        Clean up VNC session resources including browser and VNC processes.
        
        Args:
            token: Session token to clean up
        """
        session = self.sessions.get(token)
        if not session:
            return
            
        try:
            # Close browser driver
            if session.browser_driver:
                try:
                    def close_browser():
                        session.browser_driver.quit()
                    
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(None, close_browser)
                    logger.info(f"Browser closed for session {token[:8]}")
                except Exception as e:
                    logger.error(f"Error closing browser: {e}")
            
            # Kill VNC processes
            for pid_name, pid in [
                ("VNC", session.vnc_pid),
                ("Xvfb", session.xvfb_pid),
                ("Browser", session.browser_pid)
            ]:
                if pid:
                    try:
                        os.kill(pid, signal.SIGTERM)
                        logger.info(f"Terminated {pid_name} process {pid}")
                    except ProcessLookupError:
                        pass  # Process already dead
                    except Exception as e:
                        logger.error(f"Error killing {pid_name} process {pid}: {e}")
                        
            # Clean up display
            if hasattr(session, 'display'):
                try:
                    # Kill any remaining processes on the display
                    await asyncio.create_subprocess_shell(
                        f"pkill -f 'DISPLAY={session.display}'",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                except Exception:
                    pass
                    
            # Remove from tracking
            del self.sessions[token]
            if session.run_id in self.run_sessions:
                del self.run_sessions[session.run_id]
                
            session.is_active = False
            
            logger.info(f"Cleaned up VNC session {token[:8]} for run {session.run_id}")
            
        except Exception as e:
            logger.error(f"Error cleaning up VNC session {token[:8]}: {e}")
    
    async def cleanup_run_session(self, run_id: str):
        """
        Clean up VNC session for a specific run.
        
        Args:
            run_id: Test run identifier
        """
        token = self.run_sessions.get(run_id)
        if token:
            await self.cleanup_session(token)
    
    async def cleanup_expired_sessions(self):
        """Clean up all expired VNC sessions"""
        now = datetime.utcnow()
        expired_tokens = [
            token for token, session in self.sessions.items()
            if now > session.expires_at
        ]
        
        for token in expired_tokens:
            await self.cleanup_session(token)
            
        if expired_tokens:
            logger.info(f"Cleaned up {len(expired_tokens)} expired VNC sessions")
    
    async def _find_available_port(self, start_port: int) -> int:
        """
        Find an available port starting from start_port.
        
        Args:
            start_port: Port to start searching from
            
        Returns:
            Available port number
        """
        import socket
        
        for port in range(start_port, start_port + 100):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(("localhost", port))
                    return port
            except OSError:
                continue
                
        raise RuntimeError("No available ports found")

    async def _find_available_display(self) -> int:
        """
        Find an available X11 display number.
        
        Returns:
            Available display number
        """
        for display_num in range(99, 199):
            lock_file = f"/tmp/.X{display_num}-lock"
            if not os.path.exists(lock_file):
                return display_num
                
        raise RuntimeError("No available X11 displays found")


# Global VNC manager instance
vnc_manager = VNCManager()


async def get_vnc_manager() -> VNCManager:
    """Dependency injection for VNC manager"""
    return vnc_manager