import asyncio
import json
import httpx
from dataclasses import dataclass
from typing import Dict, Any, List
import logging
import re
from app.core.config import settings

logger = logging.getLogger(__name__)

@dataclass
class McpRunResult:
    status: str  # PASSED|FAILED|TIMEOUT
    step_events: list[dict]
    error: str | None = None

class SuperGatewayClient:
    """Client for communicating with MCP servers via SuperGateway"""
    
    def __init__(self, service_url: str):
        self.service_url = service_url
        # Use no read timeout to support long-lived SSE connections (must set all four params)
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=None, write=30.0, pool=10.0)
        )
        self.initialized = False
        self.session_id = None
        self.sse_task = None
        self.response_queue = asyncio.Queue()
        self._request_id = 0
    
    async def _start_sse_connection(self):
        """Start SSE connection and extract session ID"""
        try:
            async with self.client.stream(
                "GET",
                f"{self.service_url}/sse",
                headers={"Accept": "text/event-stream"}
            ) as response:
                logger.info(f"SSE connected to {self.service_url} with status: {response.status_code}")
                async for line in response.aiter_lines():
                    if line.strip():
                        if "data: /message?sessionId=" in line and not self.session_id:
                            # Extract session ID from the endpoint data
                            match = re.search(r"sessionId=([a-f0-9\-]+)", line)
                            if match:
                                self.session_id = match.group(1)
                                logger.info(f"Extracted session ID: {self.session_id}")
                                # This line isn't JSON, skip further processing
                                continue
                        
                        # Handle message responses
                        if line.startswith("event: message"):
                            continue
                        elif line.startswith("data: "):
                            data_part = line[6:]  # Remove "data: "
                            try:
                                message = json.loads(data_part)
                                await self.response_queue.put(message)
                            except json.JSONDecodeError:
                                logger.warning(f"Failed to parse SSE data: {data_part}")
        except Exception as e:
            logger.error(f"SSE connection error: {e}")
    
    async def _ensure_connected(self):
        """Ensure SSE connection is established"""
        if not self.session_id:
            if self.sse_task:
                self.sse_task.cancel()
            
            self.sse_task = asyncio.create_task(self._start_sse_connection())
            
            # Wait up to 5 seconds for session ID
            for _ in range(50):
                if self.session_id:
                    break
                await asyncio.sleep(0.1)
            
            if not self.session_id:
                raise Exception("Failed to establish SSE connection and get session ID")
    
    async def call_mcp_method(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Call an MCP method via SuperGateway"""
        await self._ensure_connected()

        async def _post_and_wait() -> Dict[str, Any]:
            # Increment request id for each call to match SSE responses
            self._request_id += 1
            request_id = self._request_id
            payload = {
                "jsonrpc": "2.0",
                "method": method,
                "params": params,
                "id": request_id
            }

            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            }

            # Send message
            response = await self.client.post(
                f"{self.service_url}/message?sessionId={self.session_id}",
                json=payload,
                headers=headers
            )

            if response.status_code != 202:
                raise Exception(f"Message not accepted: {response.status_code} - {response.text}")

            # Wait for response via SSE
            timeout_count = 0
            while timeout_count < 100:  # 10 second timeout
                try:
                    message = await asyncio.wait_for(self.response_queue.get(), timeout=0.1)
                    if message.get("id") == request_id:
                        if "error" in message:
                            error_msg = message["error"]
                            raise Exception(f"MCP call failed: {error_msg}")
                        return message.get("result", {})
                except asyncio.TimeoutError:
                    timeout_count += 1
                    continue

            raise Exception(f"Timeout waiting for response to {method}")

        try:
            try:
                return await _post_and_wait()
            except Exception as e:
                # Handle lost SSE session by reconnecting once
                err_msg = str(e)
                if "No active SSE connection" in err_msg or "503" in err_msg:
                    logger.warning("SSE session lost; attempting to reconnect and retry once")
                    # Reset session state and reconnect
                    self.session_id = None
                    if self.sse_task:
                        self.sse_task.cancel()
                        try:
                            await self.sse_task
                        except asyncio.CancelledError:
                            pass
                        self.sse_task = None
                    await self._ensure_connected()
                    return await _post_and_wait()
                raise
        except Exception as e:
            logger.error(f"Failed to call MCP method {method}: {e}")
            raise
    
    async def initialize(self) -> bool:
        """Initialize the MCP connection"""
        try:
            # Send initialize method
            await self.call_mcp_method("initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {"name": "automation-backend", "version": "1.0.0"}
            })
            
            self.initialized = True
            logger.info(f"Successfully initialized MCP connection to {self.service_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize MCP connection: {e}")
            return False
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools"""
        if not self.initialized:
            await self.initialize()
        result = await self.call_mcp_method("tools/list", {})
        return result.get("tools", [])
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a specific tool"""
        if not self.initialized:
            await self.initialize()
        return await self.call_mcp_method("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })
    
    async def health_check(self) -> bool:
        """Check if the SuperGateway service is healthy"""
        try:
            response = await self.client.get(f"{self.service_url}/healthz")
            return response.status_code in [200, 400]  # 400 is normal for health endpoint
        except Exception as e:
            logger.error(f"Health check failed for {self.service_url}: {e}")
            return False
    
    async def close(self):
        """Close the connections"""
        if self.sse_task:
            self.sse_task.cancel()
            try:
                await self.sse_task
            except asyncio.CancelledError:
                pass
        await self.client.aclose()

def get_mcp_client_for_service(service_type: str) -> SuperGatewayClient:
    """Get the appropriate MCP client based on service type"""
    if service_type == "playwright":
        return SuperGatewayClient(settings.PLAYWRIGHT_MCP_URL)
    elif service_type == "appium":
        return SuperGatewayClient(settings.APPIUM_MCP_URL)
    else:
        raise ValueError(f"Unknown service type: {service_type}")

async def ping_mcp_server(service_url: str) -> bool:
    """Check if SuperGateway MCP service is responsive"""
    client = SuperGatewayClient(service_url)
    try:
        return await client.health_check()
    finally:
        await client.close()

# Legacy compatibility functions for existing code
async def run_over_mcp(test_steps: List[Dict[str, Any]], timeout: int = 1800) -> McpRunResult:
    """Legacy compatibility wrapper"""
    events = []
    clients = {}
    
    try:
        for i, step in enumerate(test_steps, 1):
            step_event = {
                "type": "step.event",
                "step_ordinal": i,
                "step": step,
                "status": "RUNNING"
            }
            events.append(step_event)
            
            try:
                # Use playwright by default
                if "playwright" not in clients:
                    clients["playwright"] = get_mcp_client_for_service("playwright")
                
                tool_name = step.get("action", "")
                arguments = step.get("params", {})
                
                result = await clients["playwright"].call_tool(tool_name, arguments)
                
                step_event.update({
                    "status": "PASSED",
                    "result": result
                })
                
            except Exception as e:
                step_event.update({
                    "status": "FAILED", 
                    "error": str(e)
                })
                
                return McpRunResult(
                    status="FAILED",
                    step_events=events,
                    error=f"Step {i} failed: {e}"
                )
        
        return McpRunResult(status="PASSED", step_events=events)
        
    except Exception as e:
        return McpRunResult(
            status="FAILED", 
            step_events=events, 
            error=str(e)
        )
    finally:
        for client in clients.values():
            await client.close()

async def ping_mcp_server(service_name: str = "playwright") -> bool:
    """Legacy compatibility function to ping MCP server"""
    try:
        client = get_mcp_client_for_service(service_name)
        # Try to list tools as a ping
        await client.list_tools()
        await client.close()
        return True
    except Exception:
        return False
