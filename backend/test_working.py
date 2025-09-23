#!/usr/bin/env python3
import httpx
import json
import asyncio
import re

async def test_single_sse():
    print("Testing with single SSE connection")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        session_id = None
        sse_ready = asyncio.Event()
        
        async def sse_listener():
            nonlocal session_id
            try:
                async with client.stream(
                    "GET",
                    "http://playwright-mcp-gateway:3001/sse",
                    headers={"Accept": "text/event-stream"}
                ) as response:
                    print(f"SSE connected with status: {response.status_code}")
                    async for line in response.aiter_lines():
                        if line.strip():
                            print(f"SSE: {line}")
                            if "data: /message?sessionId=" in line and not session_id:
                                # Extract session ID from the endpoint data
                                match = re.search(r'sessionId=([a-f0-9\-]+)', line)
                                if match:
                                    session_id = match.group(1)
                                    print(f"Got session ID: {session_id}")
                                    sse_ready.set()
            except Exception as e:
                print(f"SSE error: {e}")
        
        # Start SSE in background
        sse_task = asyncio.create_task(sse_listener())
        
        # Wait for session ID
        await sse_ready.wait()
        
        if not session_id:
            print("Failed to get session ID")
            sse_task.cancel()
            return
            
        # Small delay to ensure SSE is stable
        await asyncio.sleep(0.5)
        
        # Send initialize message
        print("Sending initialize message...")
        payload = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            },
            "id": 1
        }
        
        response = await client.post(
            f"http://playwright-mcp-gateway:3001/message?sessionId={session_id}",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            }
        )
        
        print(f"Initialize response status: {response.status_code}")
        print(f"Initialize response: {response.text}")
        
        if response.status_code == 200:
            # Parse response for result
            resp_text = response.text
            if resp_text.startswith("event: message\ndata: "):
                json_part = resp_text.split("data: ", 1)[1].strip()
                result = json.loads(json_part)
                print(f"Initialize result: {json.dumps(result, indent=2)}")
            
            # Send initialized notification
            print("Sending initialized notification...")
            initialized_payload = {
                "jsonrpc": "2.0",
                "method": "initialized",
                "params": {}
            }
            
            await asyncio.sleep(0.5)
            response = await client.post(
                f"http://playwright-mcp-gateway:3001/message?sessionId={session_id}",
                json=initialized_payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream"
                }
            )
            
            print(f"Initialized response status: {response.status_code}")
            
            # List tools
            print("Listing tools...")
            tools_payload = {
                "jsonrpc": "2.0",
                "method": "tools/list",
                "params": {},
                "id": 2
            }
            
            await asyncio.sleep(0.5)
            response = await client.post(
                f"http://playwright-mcp-gateway:3001/message?sessionId={session_id}",
                json=tools_payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream"
                }
            )
            
            print(f"Tools response status: {response.status_code}")
            resp_text = response.text
            if resp_text.startswith("event: message\ndata: "):
                json_part = resp_text.split("data: ", 1)[1].strip()
                result = json.loads(json_part)
                tools = result.get("result", {}).get("tools", [])
                print(f"Found {len(tools)} tools:")
                for tool in tools[:3]:  # Show first 3
                    print(f"  - {tool.get('name', 'unknown')}")
        
        # Keep SSE alive for a bit then cancel
        await asyncio.sleep(2)
        sse_task.cancel()
        try:
            await sse_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(test_single_sse())