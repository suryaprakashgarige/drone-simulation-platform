# 🛸 Drone Simulation & Monitoring Platform

> Automated CI/CD Deployment of a Drone Simulation and Monitoring Platform — DevOps + Aeronautical Engineering Semester Project

---

## 📋 Overview

This project combines **drone flight simulation** with an **automated CI/CD software delivery pipeline**. It demonstrates:

- Real-time drone telemetry simulation (altitude, speed, battery, heading, GPS)
- Web-based monitoring dashboard with live data visualization
- RESTful API backend with health checks and metrics
- Containerized deployment using Docker Compose
- Automated CI/CD pipeline using GitHub Actions
- Observability stack with Prometheus & Grafana

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Developer Workflow                     │
│  Developer → Git Push → GitHub Actions (CI/CD) → Deploy  │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│              Docker Compose Application Stack             │
│                                                           │
│  ┌──────────────┐    ┌──────────────┐                     │
│  │  Simulation   │───▶│   Backend    │──▶ :8000            │
│  │  Engine (Py)  │    │  (FastAPI)   │                     │
│  └──────────────┘    └──────┬───────┘                     │
│                              │                             │
│                    ┌─────────┼──────────┐                  │
│                    ▼         ▼          ▼                   │
│             ┌──────────┐ ┌────────┐ ┌────────┐             │
│             │ Frontend │ │ Prome- │ │Grafana │             │
│             │ (Nginx)  │ │ theus  │ │        │             │
│             │  :3000   │ │ :9090  │ │ :3001  │             │
│             └──────────┘ └────────┘ └────────┘             │
└─────────────────────────────────────────────────────────┘
```

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Simulation | Python 3.11 | Drone telemetry data generation |
| Backend | FastAPI + Uvicorn | REST API server |
| Frontend | HTML/CSS/JS + Nginx | Monitoring dashboard |
| Containers | Docker + Docker Compose | Service orchestration |
| CI/CD | GitHub Actions | Automated pipeline |
| Monitoring | Prometheus + Grafana | Metrics & dashboards |
| Version Control | Git + GitHub | Source management |

## 📁 Project Structure

```
Drone/
├── .github/workflows/
│   └── ci.yml                    # CI/CD pipeline
├── backend/
│   ├── main.py                   # FastAPI application
│   ├── test_main.py              # Pytest test suite
│   └── requirements.txt          # Python dependencies
├── simulation/
│   └── drone_sim.py              # Drone telemetry simulator
├── frontend/
│   ├── index.html                # Dashboard UI
│   ├── style.css                 # Dark theme styles
│   └── script.js                 # Polling & visualization
├── monitoring/
│   ├── prometheus.yml            # Prometheus config
│   └── grafana/
│       ├── dashboard.json        # Pre-built dashboard
│       └── provisioning/         # Auto-provisioning configs
├── Dockerfile                    # Backend container
├── Dockerfile.frontend           # Frontend container
├── nginx.conf                    # Nginx reverse proxy
├── docker-compose.yml            # Full stack orchestration
└── README.md                     # This file
```

## 🚀 Quick Start

### Prerequisites

- [Python 3.11+](https://python.org)
- [Docker Desktop](https://docker.com/products/docker-desktop)
- [Git](https://git-scm.com)

### Option 1: Run with Docker Compose (Recommended)

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/drone-simulation-platform.git
cd drone-simulation-platform

# Start all services
docker compose up -d --build

# Access the services
# Dashboard:   http://localhost:3000
# Backend API: http://localhost:8000
# Prometheus:  http://localhost:9090
# Grafana:     http://localhost:3001 (admin/admin)
```

### Option 2: Run Locally (Without Docker)

```bash
# Install Python dependencies
pip install -r backend/requirements.txt

# Start the backend server
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Open frontend/index.html in your browser
# Or serve it with: python -m http.server 3000 --directory frontend
```

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/status` | Application health check |
| `GET` | `/telemetry` | Current drone telemetry |
| `GET` | `/telemetry/history?points=60` | Historical telemetry data |
| `POST` | `/mission/start` | Start a new mission |
| `POST` | `/mission/stop` | Stop current mission |
| `POST` | `/mission/reset` | Reset simulator |
| `GET` | `/metrics` | Prometheus metrics |
| `GET` | `/docs` | Interactive API docs (Swagger) |

### Example: Get Telemetry

```bash
curl http://localhost:8000/telemetry | python -m json.tool
```

Response:
```json
{
    "timestamp": "2026-05-01T01:00:00+00:00",
    "altitude": 245.67,
    "speed": 72.34,
    "battery": 85.20,
    "heading": 127.45,
    "latitude": 17.389200,
    "longitude": 78.491500,
    "mission_status": "Active",
    "signal_strength": 94.50,
    "temperature": 28.30,
    "wind_speed": 8.20,
    "mission_time": 120
}
```

## 🔄 CI/CD Pipeline

The GitHub Actions pipeline runs automatically on every push to `main`:

```
┌──────────┐    ┌──────────────┐    ┌──────────┐
│   Test   │───▶│    Build     │───▶│  Deploy  │
│          │    │   & Verify   │    │(Simulated)│
├──────────┤    ├──────────────┤    ├──────────┤
│ • Lint   │    │ • Build imgs │    │ • Notify │
│ • pytest │    │ • Compose up │    │ • Log    │
│          │    │ • Health chk │    │          │
└──────────┘    └──────────────┘    └──────────┘
```

### Running Tests Locally

```bash
pip install -r backend/requirements.txt anyio
python -m pytest backend/test_main.py -v
```

## 📊 Monitoring

### Prometheus (http://localhost:9090)
Collects HTTP metrics from the backend including:
- Request count & rate
- Request duration (p50, p95, p99)
- Active requests
- Error rates

### Grafana (http://localhost:3001)
Pre-configured dashboard with:
- HTTP Request Rate panel
- Response Duration panel
- Active Requests gauge
- Application Uptime
- Error Rate tracking

**Login:** admin / admin

## 🧪 Telemetry Simulation

The simulator generates realistic flight data:

| Parameter | Range | Behavior |
|---|---|---|
| Altitude | 0–500m | Random walk toward target |
| Speed | 0–120 km/h | Varies with mission phase |
| Battery | 100%–0% | Drains based on altitude & speed |
| Heading | 0–360° | Navigates between waypoints |
| Position | Hyderabad area | Circular patrol route |
| Signal | 60–100% | Slight variation |
| Temperature | 25–45°C | Increases with flight time |

### Mission States
- **Idle** — Drone on ground, no activity
- **Active** — Mission in progress, telemetry updating
- **Low Battery** — Battery < 15%, reduced performance
- **Returning** — Battery < 5%, returning to base

## 🛑 Stopping Services

```bash
# Stop all containers
docker compose down

# Stop and remove volumes (data reset)
docker compose down -v
```

## 🔮 Future Enhancements

- 3D flight path visualization (Three.js / Cesium)
- Multi-drone simulation
- Weather effect integration
- Alert notifications (email/Slack)
- Kubernetes deployment manifests
- Infrastructure as Code (Terraform)

---

**Built with ❤️ for DevOps + Aeronautical Engineering**
