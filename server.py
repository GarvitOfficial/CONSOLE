"""Console Server Factory & Streamable HTTP Transport Setup.

This module provides the entrypoint factory for the Console Model Context Protocol (MCP) server,
exposing the Streamable HTTP transport required for Alexa+ voice integration.
"""

from __future__ import annotations
import uvicorn
from starlette.applications import Starlette
from console.config import HOST, PORT, LOG_LEVEL
from console.mcp_app import create_asgi_app

def create_app() -> Starlette:
    """Create and configure the Streamable HTTP ASGI application."""
    return create_asgi_app()

def run_server(host: str = HOST, port: int = PORT) -> None:
    """Launch the Console MCP server over Streamable HTTP transport."""
    print(f"🚀 Starting Console MCP Server on http://{host}:{port}")
    print(f"📡 MCP Streamable HTTP endpoint active at: http://{host}:{port}/mcp")
    print(f"📊 Control Plane Dashboard active at:   http://{host}:{port}/")
    print(f"💓 Health Check endpoint:               http://{host}:{port}/health")
    uvicorn.run("main:app", host=host, port=port, log_level=LOG_LEVEL.lower(), reload=False)

if __name__ == "__main__":
    run_server()
