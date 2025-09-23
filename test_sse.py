#!/usr/bin/env python3
import httpx
import json
import uuid
import asyncio

async def test_sse_first():
    session_id = str(uuid.uuid4())
    
    async with httpx.AsyncClient() as client:
        print(f"Testing SSE-first approach with sessionId: {session_id}")
        
        # Try connecting to SSE endpoint first
        print("1. Connecting to SSE endpoint...")
        try:
            async with client.stream(
                "GET",
                f"http://playwright-mcp-gateway:3001/sse?sessionId={session_id}",
                headers={"Accept": "text/event-stream"}
            ) as response:
                print(f"SSE Response status: {response.status_code}")
                print(f"SSE Response headers: {dict(response.headers)}")
                
                # Read one event to establish connection
                async for line in response.aiter_lines():
                    print(f"SSE line: {line}")
                    if line.strip():
                        break
        except Exception as e:
            print(f"SSE error: {e}")
        
        # Now try the message endpoint
        print("2. Trying message endpoint...")
        payload = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            },
            "id": 1,
            "sessionId": session_id
        }
        
        response = await client.post(
            "http://playwright-mcp-gateway:3001/message",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            }
        )
        
        print(f"Message Response status: {response.status_code}")
        print(f"Message Response text: {response.text}")

if __name__ == "__main__":
    asyncio.run(test_sse_first())