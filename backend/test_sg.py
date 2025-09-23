#!/usr/bin/env python3
import httpx
import json
import uuid

async def test_supergateway():
    session_id = str(uuid.uuid4())
    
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
    
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    }
    
    async with httpx.AsyncClient() as client:
        print(f"Testing with sessionId: {session_id}")
        print(f"Payload: {json.dumps(payload, indent=2)}")
        
        response = await client.post(
            "http://playwright-mcp-gateway:3001/message",
            json=payload,
            headers=headers
        )
        
        print(f"Response status: {response.status_code}")
        print(f"Response headers: {dict(response.headers)}")
        print(f"Response text: {response.text}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_supergateway())