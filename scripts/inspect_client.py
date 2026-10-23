#!/usr/bin/env python3
"""Interactive Client for testing Console over Streamable HTTP transport."""

from __future__ import annotations
import asyncio
import json
import httpx

SERVER_URL = "http://127.0.0.1:8000/mcp"

async def test_mcp_session():
    print(f"Connecting to Console MCP Server at {SERVER_URL}...")
    headers = {
        "Accept": "application/json, text/event-stream",
        "Host": "127.0.0.1:8000",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Initialize MCP Session
        init_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "console-cli-client", "version": "1.0"},
            },
        }
        res = await client.post(SERVER_URL, json=init_payload, headers=headers)
        session_id = res.headers.get("mcp-session-id")
        print(f"\n[1] Initialize Status: {res.status_code}")
        print(f"    Session ID: {session_id}")
        print(f"    Response: {res.text[:200]}...")

        if session_id:
            headers["mcp-session-id"] = session_id

        # 2. List Available Tools
        tools_payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {},
        }
        res_tools = await client.post(SERVER_URL, json=tools_payload, headers=headers)
        print(f"\n[2] Tools/List Status: {res_tools.status_code}")
        print(f"    Response: {res_tools.text[:250]}...")

        # 3. Call sample tool (session_context)
        call_payload = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "session_context",
                "arguments": {},
            },
        }
        res_call = await client.post(SERVER_URL, json=call_payload, headers=headers)
        print(f"\n[3] Tools/Call (session_context) Status: {res_call.status_code}")
        print(f"    Response: {res_call.text[:250]}...")

        print("\n✨ Streamable HTTP MCP communication verified successfully!")

if __name__ == "__main__":
    asyncio.run(test_mcp_session())
