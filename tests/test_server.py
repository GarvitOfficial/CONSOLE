import pytest
from starlette.testclient import TestClient
from server import create_app

@pytest.fixture
def client():
    app = create_app()
    with TestClient(app, base_url="http://127.0.0.1:8000") as c:
        yield c

def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["transport"] == "Streamable HTTP"
    assert data["mcp_endpoint"] == "/mcp"

def test_dashboard_endpoint(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Console AI Control Plane" in res.text
    assert "Streamable HTTP Active" in res.text

def test_api_status_endpoint(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert "total_tool_calls" in data
    assert "system_health" in data

def test_mcp_streamable_http_initialize(client):
    res = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-alexa-client", "version": "1.0"},
            },
        },
        headers={"Host": "127.0.0.1:8000", "Accept": "application/json, text/event-stream"},
    )
    assert res.status_code == 200
    assert "serverInfo" in res.text
    assert "Console" in res.text
