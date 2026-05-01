# backend/test_main.py
"""
Test suite for the Drone Simulation Platform API.
Run with: pytest backend/test_main.py -v
"""

import pytest
from httpx import AsyncClient, ASGITransport
from backend.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_status_endpoint(client):
    """Test that /status returns healthy response."""
    response = await client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "drone-simulation-platform"
    assert "version" in data


@pytest.mark.anyio
async def test_telemetry_endpoint(client):
    """Test that /telemetry returns valid telemetry schema."""
    response = await client.get("/telemetry")
    assert response.status_code == 200
    data = response.json()
    required_keys = [
        "timestamp", "altitude", "speed", "battery",
        "heading", "latitude", "longitude", "mission_status"
    ]
    for key in required_keys:
        assert key in data, f"Missing key: {key}"


@pytest.mark.anyio
async def test_telemetry_values_in_range(client):
    """Test that telemetry values are within expected ranges."""
    response = await client.get("/telemetry")
    data = response.json()
    assert 0 <= data["altitude"] <= 500
    assert 0 <= data["speed"] <= 120
    assert 0 <= data["battery"] <= 100
    assert 0 <= data["heading"] <= 360


@pytest.mark.anyio
async def test_mission_start(client):
    """Test starting a mission."""
    response = await client.post("/mission/start")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["started", "already_active"]


@pytest.mark.anyio
async def test_mission_stop(client):
    """Test stopping a mission."""
    # Start first, then stop
    await client.post("/mission/start")
    response = await client.post("/mission/stop")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["stopped", "already_idle"]


@pytest.mark.anyio
async def test_mission_reset(client):
    """Test resetting the simulator."""
    response = await client.post("/mission/reset")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "reset"

    # Verify telemetry is reset
    telemetry = await client.get("/telemetry")
    t_data = telemetry.json()
    assert t_data["mission_status"] == "Idle"


@pytest.mark.anyio
async def test_telemetry_history(client):
    """Test that /telemetry/history returns a list."""
    response = await client.get("/telemetry/history")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.anyio
async def test_telemetry_history_limit(client):
    """Test that history respects the points parameter."""
    response = await client.get("/telemetry/history?points=5")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) <= 5


@pytest.mark.anyio
async def test_mission_double_start(client):
    """Test that starting an already active mission returns appropriate response."""
    await client.post("/mission/start")
    response = await client.post("/mission/start")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "already_active"
    # Cleanup
    await client.post("/mission/reset")
