#!/usr/bin/env python3
import httpx
import json
import uuid
import asyncio
import threading
import time

async def test_full_workflow():
    session_id = str(uuid.uuid4())
    
    print(f"Testing full SSE + Message workflow with sessionId: {session_id}")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Start SSE connection in background
        print("1. Starting SSE connection...")
        
        async def sse_listener():
            try:
                async with client.stream(
                    "GET",
                    f"http://playwright-mcp-gateway:3001/sse?sessionId={session_id}",
                    headers={"Accept": "text/event-stream"}
                ) as response:
                    print(f"SSE connected with status: {response.status_code}")
                    async for line in response.aiter_lines():
                        if line.strip():
                            print(f"SSE event: {line}")
            except Exception as e:
                print(f"SSE error: {e}")
        
        # Start SSE in background
        sse_task = asyncio.create_task(sse_listener())
        
        # Wait a moment for SSE to establish
        await asyncio.sleep(1)
        
        # Step 2: Send initialize message
        print("2. Sending initialize message...")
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
            # Step 3: Send initialized notification
            print("3. Sending initialized notification...")
            initialized_payload = {
                "jsonrpc": "2.0",
                "method": "initialized",
                "params": {}
            }
            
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
            
            # Step 4: List tools
            print("4. Listing tools...")
            tools_payload = {
                "jsonrpc": "2.0",
                "method": "tools/list",
                "params": {},
                "id": 2
            }
            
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
        
        # Cancel SSE task
        sse_task.cancel()
        try:
            await sse_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    asyncio.run(test_full_workflow())