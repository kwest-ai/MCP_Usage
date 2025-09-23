#!/usr/bin/env python3
import httpx
import json
import asyncio
import re

async def test_with_returned_session():
    print("Testing with SSE-provided session ID")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Connect to SSE and extract session ID
        print("1. Connecting to SSE to get session ID...")
        
        session_id = None
        async with client.stream(
            "GET",
            "http://playwright-mcp-gateway:3001/sse",
            headers={"Accept": "text/event-stream"}
        ) as response:
            print(f"SSE connected with status: {response.status_code}")
            async for line in response.aiter_lines():
                if line.strip():
                    print(f"SSE event: {line}")
                    if "data: /message?sessionId=" in line:
                        # Extract session ID from the endpoint data
                        match = re.search(r'sessionId=([a-f0-9\-]+)', line)
                        if match:
                            session_id = match.group(1)
                            print(f"Extracted session ID: {session_id}")
                            break
        
        if not session_id:
            print("Failed to extract session ID from SSE")
            return
        
        # Step 2: Start a new SSE connection with the correct session ID
        print("2. Starting SSE with correct session ID...")
        
        async def sse_listener():
            try:
                async with client.stream(
                    "GET",
                    f"http://playwright-mcp-gateway:3001/sse?sessionId={session_id}",
                    headers={"Accept": "text/event-stream"}
                ) as response:
                    print(f"SSE reconnected with status: {response.status_code}")
                    async for line in response.aiter_lines():
                        if line.strip():
                            print(f"SSE: {line}")
            except Exception as e:
                print(f"SSE error: {e}")
        
        # Start SSE in background
        sse_task = asyncio.create_task(sse_listener())
        
        # Wait for SSE to establish
        await asyncio.sleep(1)
        
        # Step 3: Send initialize message
        print("3. Sending initialize message...")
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
            # Step 4: Send initialized notification
            print("4. Sending initialized notification...")
            initialized_payload = {
                "jsonrpc": "2.0",
                "method": "initialized",
                "params": {}
            }
            
            await asyncio.sleep(0.5)  # Small delay
            response = await client.post(
                f"http://playwright-mcp-gateway:3001/message?sessionId={session_id}",
                json=initialized_payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream"
                }
            )
            
            print(f"Initialized response status: {response.status_code}")
            print(f"Initialized response: {response.text}")
            
            # Step 5: List tools
            print("5. Listing tools...")
            tools_payload = {
                "jsonrpc": "2.0",
                "method": "tools/list",
                "params": {},
                "id": 2
            }
            
            await asyncio.sleep(0.5)  # Small delay
            response = await client.post(
                f"http://playwright-mcp-gateway:3001/message?sessionId={session_id}",
                json=tools_payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream"
                }
            )
            
            print(f"Tools response status: {response.status_code}")
            print(f"Tools response: {response.text}")
        
        # Wait a bit then cancel SSE
        await asyncio.sleep(2)
        sse_task.cancel()
        try:
            await sse_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(test_with_returned_session())