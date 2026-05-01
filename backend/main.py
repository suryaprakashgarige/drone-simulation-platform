# backend/main.py
"""
Drone Simulation Platform — FastAPI Backend
Exposes REST API for drone telemetry, mission control, and health monitoring.
"""

import sys
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

# Add project root to path so simulation module is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation.drone_sim import DroneSimulator


# --- Application Lifespan ---

simulator = DroneSimulator()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start/stop the drone simulation background loop."""
    simulator.start_background_loop(interval=1.0)
    yield
    simulator.stop_background_loop()


# --- App Setup ---

app = FastAPI(
    title="Drone Simulation Platform API",
    description="REST API for drone telemetry monitoring and mission control",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics instrumentation
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


# --- Endpoints ---

@app.get("/status")
async def get_status():
    """Application health check endpoint."""
    return {
        "status": "ok",
        "service": "drone-simulation-platform",
        "version": "1.0.0",
    }


@app.get("/telemetry")
async def get_telemetry():
    """Get current drone telemetry snapshot."""
    return simulator.get_telemetry()


@app.get("/telemetry/history")
async def get_telemetry_history(points: int = 60):
    """Get historical telemetry data.

    Args:
        points: Number of historical data points to return (max 120).
    """
    points = min(points, 120)
    return simulator.get_history(points)


@app.post("/mission/start")
async def start_mission():
    """Start a new drone mission."""
    result = simulator.start_mission()
    return result


@app.post("/mission/stop")
async def stop_mission():
    """Stop the current drone mission."""
    result = simulator.stop_mission()
    return result


@app.post("/mission/reset")
async def reset_mission():
    """Reset the drone simulator to initial state."""
    simulator.reset()
    return {"status": "reset", "message": "Simulator reset to initial state"}
