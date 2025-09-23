#!/usr/bin/env python3
import httpx
import json
import uuid
import asyncio

async def test_with_headers():
    session_id = str(uuid.uuid4())
    
    async with httpx.AsyncClient() as client:
        print(f"Testing with headers, sessionId: {session_id}")
        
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
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "x-session-id": session_id,
            "session-id": session_id,
            "sessionId": session_id
        }
        
        response = await client.post(
            "http://playwright-mcp-gateway:3001/message",
            json=payload,
            headers=headers
        )
        
        print(f"Response status: {response.status_code}")
        print(f"Response text: {response.text}")

if __name__ == "__main__":
    asyncio.run(test_with_headers())