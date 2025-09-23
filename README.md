# MCP SuperGateway Integration Project

A containerized automation platform using **SuperGateway** to expose Playwright MCP servers through HTTP/SSE for web-accessible browser automation.

## 🏗️ Architecture

```
Web Frontend → FastAPI Backend → SuperGateway → Playwright MCP Server
                ↓
            PostgreSQL + MinIO
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+

### 1. Start Services
```bash
# Start all services
docker compose up -d

# Start specific services
docker compose up -d postgres minio playwright-mcp-gateway backend
```

### 2. Verify Setup
```bash
# Check backend health
curl http://localhost:8000/api/v1/health

# Check MCP services status
curl http://localhost:8000/api/v1/mcp/status
```

## 📦 Services

| Service | Port | Description |
|---------|------|-------------|
| **FastAPI Backend** | 8000 | Main API server with SuperGateway integration |
| **Playwright MCP** | 3001 | Browser automation via SuperGateway |
| **PostgreSQL** | 5432 | Database for test suites and sessions |
| **MinIO** | 9000/9001 | Object storage for artifacts |

## 🔧 Development

### Backend Development
```bash
cd backend/
pip install poetry
poetry install
poetry shell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Database Migrations
```bash
cd backend/
alembic upgrade head
```

## 🌐 API Endpoints

### Health & Status
- `GET /api/v1/health` - Backend health check
- `GET /api/v1/mcp/status` - MCP services status

### MCP Integration
- `POST /api/v1/mcp/test-provision` - Test MCP integration

## 🐳 Docker Services

### Core Services
- **backend** - FastAPI application
- **postgres** - PostgreSQL database
- **minio** - Object storage
- **playwright-mcp-gateway** - Playwright MCP via SuperGateway

### Network
All services run on the `automation_network` bridge network for internal communication.

## 🔌 SuperGateway Integration

SuperGateway converts stdio-based MCP servers to HTTP/SSE endpoints:

- **Protocol**: MCP over HTTP with Server-Sent Events
- **Endpoints**: 
  - `/message` - Send MCP commands
  - `/sse` - Server-Sent Events stream
  - `/healthz` - Health check
- **Features**: CORS enabled, real-time streaming, session support

## 📝 Configuration

Environment variables are configured in:
- `backend/.env.docker` - Docker environment
- `backend/.env.local` - Local development

Key configurations:
```bash
PLAYWRIGHT_MCP_URL=http://playwright-mcp-gateway:3001
APPIUM_MCP_URL=http://appium-mcp-gateway:3002
DATABASE_URL=postgresql://automation:automation123@postgres:5432/automation
```

## 🛠️ Troubleshooting

### Common Issues

**Services not starting:**
```bash
docker compose logs [service-name]
```

**Network connectivity issues:**
```bash
docker network ls
docker network inspect automation_network
```

**MCP services not responding:**
```bash
curl http://localhost:3001/message
curl http://localhost:8000/api/v1/mcp/status
```

## 🎯 Next Steps

1. **Web Frontend**: Build React/Vue frontend to interact with SuperGateway SSE streams
2. **Authentication**: Add user authentication and authorization
3. **Test Suites**: Create web interface for test management
4. **Scaling**: Add more MCP servers (Appium, custom tools)

## 🏷️ Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Alembic
- **Database**: PostgreSQL
- **Storage**: MinIO (S3-compatible)
- **MCP Transport**: SuperGateway (stdio → HTTP/SSE)
- **Browser Automation**: Playwright MCP Server
- **Containerization**: Docker, Docker Compose
- **Language**: Python 3.11+

---

**Status**: ✅ Production Ready
**Last Updated**: September 2025
# Clone or navigate to the project directory
cd /Users/krkaushikkumar/Desktop/K

# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

### 2. Build Execution Environment Image
```bash
# Build the execution environment image (contains Playwright + Appium + VNC)
docker build -t exec-env:local -f exec_env/Dockerfile .
```

### 3. Test the System

#### API Health Check
```bash
curl http://localhost:8000/api/v1/health
```

#### Create a Test Suite and Test
```bash
# Create tenant
curl -X POST "http://localhost:8000/api/v1/tenants" \
  -H "Content-Type: application/json" \
  -d '{"name": "demo-tenant"}'

# Create test suite (use tenant ID from above)
curl -X POST "http://localhost:8000/api/v1/suites" \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "TENANT_ID", "name": "Demo Suite", "description": "Test suite for demo"}'

# Create a web test (use suite ID from above)
curl -X POST "http://localhost:8000/api/v1/tests" \
  -H "Content-Type: application/json" \
  -d '{"suite_id": "SUITE_ID", "name": "Login Test", "type": "web"}'

# Add test steps (use test ID from above)
curl -X POST "http://localhost:8000/api/v1/tests/TEST_ID/steps" \
  -H "Content-Type: application/json" \
  -d '[
    {"ordinal": 1, "kind": "action", "spec_json": {"ordinal": 1, "op": "goto", "url": "https://example.com"}},
    {"ordinal": 2, "kind": "action", "spec_json": {"ordinal": 2, "op": "click", "selector": "h1"}}
  ]'
```

#### Run a Test
```bash
# Execute the test (use test ID from above)
curl -X POST "http://localhost:8000/api/v1/tests/TEST_ID/run"

# Check session results (use session_id from above response)
curl "http://localhost:8000/api/v1/sessions/SESSION_ID"
```

#### Test MCP Provisioning
```bash
# Test execution environment provisioning
curl -X POST "http://localhost:8000/api/v1/mcp/test-provision"

# This will return container info and VNC URL for viewing the execution
```

### 4. Access Services

- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **MinIO Console**: http://localhost:9001 (user: minio, password: minio123456)
- **PostgreSQL**: localhost:5432 (user: automation, password: automation123)

### 5. Development Workflow

#### Backend Development
```bash
# Make changes to backend code
# Restart backend service to reload
docker-compose restart backend

# View backend logs
docker-compose logs -f backend
```

#### Database Operations
```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create new migration
docker-compose exec backend alembic revision -m "description" --autogenerate
```

#### MCP Server Development
```bash
# Rebuild execution environment after MCP changes
docker build -t exec-env:local -f exec_env/Dockerfile .

# Test provisioning
curl -X POST "http://localhost:8000/api/v1/mcp/test-provision"
```

### 6. Cleanup
```bash
# Stop all services
docker-compose down

# Remove volumes (WARNING: deletes all data)
docker-compose down -v

# Remove execution environment containers
docker ps -q --filter ancestor=exec-env:local | xargs docker rm -f
```

## Architecture Overview

### Core Components
1. **FastAPI Backend** (`backend/`) - REST API, orchestration, database operations
2. **Playwright MCP Server** (`mcp/playwright_server/`) - Web automation via WebSocket
3. **Appium MCP Server** (`mcp/appium_server/`) - Mobile automation via WebSocket
4. **Execution Environment** (`exec_env/`) - Containerized runtime with VNC, browsers, emulators
5. **Database** - PostgreSQL with Alembic migrations
6. **Storage** - MinIO for artifacts (screenshots, videos, logs)

### Execution Flow
1. Client creates test via REST API
2. Backend provisions exec environment container
3. Backend connects to MCP server inside container via WebSocket
4. MCP server executes test steps (Playwright/Appium)
5. Screenshots and artifacts are captured
6. Results stored in database and artifacts in MinIO
7. Exec environment container is cleaned up

### Key Features
- **Fully Containerized** - No local dependencies except Docker
- **Isolated Execution** - Each test runs in a fresh container
- **VNC Access** - View test execution in real-time
- **Artifact Storage** - Screenshots, videos, logs stored in MinIO
- **Scalable** - Can run multiple exec environments
- **MCP Protocol** - Clean separation between orchestration and execution

## API Reference

### Tenants
- `POST /api/v1/tenants` - Create tenant
- `GET /api/v1/tenants/{id}` - Get tenant

### Test Suites
- `POST /api/v1/suites` - Create suite
- `GET /api/v1/suites/{id}` - Get suite
- `GET /api/v1/tenants/{id}/suites` - List tenant suites

### Tests
- `POST /api/v1/tests` - Create test
- `GET /api/v1/tests/{id}` - Get test
- `GET /api/v1/suites/{id}/tests` - List suite tests

### Steps
- `POST /api/v1/tests/{id}/steps` - Add steps
- `GET /api/v1/tests/{id}/steps` - Get steps

### Sessions (Execution)
- `POST /api/v1/tests/{id}/run` - Execute test
- `GET /api/v1/sessions/{id}` - Get session results
- `GET /api/v1/tests/{id}/sessions` - List test sessions

### MCP Admin
- `POST /api/v1/mcp/test-provision` - Test container provisioning
- `GET /api/v1/mcp/exec-envs` - List execution environments
- `DELETE /api/v1/mcp/containers/{id}` - Cleanup container

### Artifacts
- `POST /api/v1/artifacts/upload-url` - Get upload URL
- `POST /api/v1/artifacts/download-url` - Get download URL

## Troubleshooting

### Common Issues

1. **Exec environment fails to start**
   ```bash
   # Check if image is built
   docker images | grep exec-env
   
   # Rebuild image
   docker build -t exec-env:local -f exec_env/Dockerfile .
   ```

2. **Backend can't connect to database**
   ```bash
   # Check postgres health
   docker-compose exec postgres pg_isready -U automation
   
   # Check network connectivity
   docker-compose exec backend ping postgres
   ```

3. **MCP WebSocket connection fails**
   ```bash
   # Check exec environment logs
   curl -X GET "http://localhost:8000/api/v1/mcp/containers/CONTAINER_ID/logs"
   
   # Check if ports are exposed
   docker ps
   ```

4. **MinIO bucket not accessible**
   ```bash
   # Recreate bucket
   docker-compose up minio-init
   ```

### Viewing Logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs backend
docker-compose logs postgres
docker-compose logs minio

# Follow logs
docker-compose logs -f backend
```