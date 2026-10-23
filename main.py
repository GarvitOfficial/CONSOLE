"""Console: Main Entry Point.

Exposes `app` for running with:
    uvicorn main:app --port 8000
Or direct execution:
    python main.py
"""

from __future__ import annotations
import sys
import uvicorn
from console.config import HOST, PORT, LOG_LEVEL
from server import create_app

# The primary ASGI application instance exposing Streamable HTTP at /mcp
app = create_app()

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else PORT
    print(f"🚀 Launching Console MCP Server (Streamable HTTP)")
    print(f"📡 Endpoint: http://{HOST}:{port}/mcp")
    print(f"🌐 Dashboard: http://{HOST}:{port}/")
    uvicorn.run(app, host=HOST, port=port, log_level=LOG_LEVEL.lower())
