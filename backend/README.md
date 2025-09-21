# QA Test Execution Service

A deterministic, auditable test execution service built with FastAPI, PostgreSQL, Redis, MinIO, and Playwright. Provides multi-tenant test execution with real-time VNC streaming, comprehensive audit logging, and performance monitoring.

## 🏗️ Architecture Overview

### Core Components

- **FastAPI Application**: RESTful API with JWT authentication and multi-tenant support
- **PostgreSQL**: Primary database with tenant isolation and audit logging
- **Redis**: Job queue (RQ) and real-time event streaming (pub/sub)
- **MinIO**: S3-compatible object storage for test artifacts
- **Playwright**: Browser automation with VNC support for live viewing
- **Docker**: Containerized deployment with multi-service orchestration

### Key Features

- **Multi-tenant Architecture**: Complete tenant isolation for data and resources
- **Real-time Test Streaming**: VNC-enabled workers for live test viewing
- **Comprehensive Audit Logging**: All actions tracked with structured logging
- **Performance Monitoring**: System metrics and telemetry collection
- **Artifact Management**: Secure storage and retrieval of test artifacts
- **Event-driven Architecture**: Real-time updates via WebSocket/SSE

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- Git

### 1. Clone and Setup

```bash
git clone <repository-url>
cd backend
./docker/manage.sh setup
```

### 2. Start Services

```bash
# Start core services
./docker/manage.sh start

# Or start with nginx reverse proxy
./docker/manage.sh start proxy

# Start with metrics collection
./docker/manage.sh start metrics
```

### 3. Access Services

- **API Server**: http://localhost:8080
- **API Documentation**: http://localhost:8080/docs
- **MinIO Console**: http://localhost:9001 (admin/password123)
- **RQ Dashboard**: http://localhost:9181
- **VNC Viewer**: vnc://localhost:5900

## 📚 API Documentation

### Authentication

All API endpoints require JWT authentication. Obtain a token by registering/logging in:

```bash
# Register a new user
curl -X POST http://localhost:8080/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password",
    "tenant_id": "my-tenant"
  }'

# Login
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password"
  }'
```

### Core Endpoints

#### Test Specifications

```bash
# Create a test specification
curl -X POST http://localhost:8080/api/v1/tests \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Login Test",
    "description": "Test user login functionality",
    "spec_type": "playwright",
    "configuration": {
      "baseUrl": "https://example.com",
      "browser": "chromium",
      "headless": false
    },
    "test_data": {
      "username": "testuser",
      "password": "testpass"
    }
  }'

# List test specifications
curl -X GET http://localhost:8080/api/v1/tests \
  -H "Authorization: Bearer <token>"
```

#### Test Execution

```bash
# Execute a test
curl -X POST http://localhost:8080/api/v1/runs \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "test_spec_id": "<test-spec-id>",
    "environment": "staging",
    "parallel_workers": 1,
    "configuration_overrides": {
      "timeout": 30000
    }
  }'

# Get test run status
curl -X GET http://localhost:8080/api/v1/runs/<run-id> \
  -H "Authorization: Bearer <token>"

# Get real-time events
curl -X GET http://localhost:8080/api/v1/events/stream/<run-id> \
  -H "Authorization: Bearer <token>" \
  -H "Accept: text/event-stream"
```

#### VNC Streaming

```bash
# Get VNC connection details
curl -X GET http://localhost:8080/api/v1/vnc/runs/<run-id>/connection \
  -H "Authorization: Bearer <token>"

# Connect with VNC viewer
vncviewer localhost:5900
```

#### Artifacts

```bash
# List test artifacts
curl -X GET http://localhost:8080/api/v1/artifacts/runs/<run-id> \
  -H "Authorization: Bearer <token>"

# Download artifact (redirects to presigned URL)
curl -X GET http://localhost:8080/api/v1/artifacts/<artifact-id>/download \
  -H "Authorization: Bearer <token>" \
  -L -o artifact.zip
```

#### Audit and Telemetry

```bash
# Get audit events
curl -X GET http://localhost:8080/api/v1/telemetry/audit-events \
  -H "Authorization: Bearer <token>"

# Get system health
curl -X GET http://localhost:8080/api/v1/telemetry/health \
  -H "Authorization: Bearer <token>"

# Get performance metrics
curl -X GET http://localhost:8080/api/v1/telemetry/metrics \
  -H "Authorization: Bearer <token>"
```

## 🔧 Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:port/db
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30

# Redis
REDIS_URL=redis://host:port/0
REDIS_POOL_SIZE=20

# Storage (MinIO/S3)
STORAGE_ENDPOINT=http://minio:9000
STORAGE_ACCESS_KEY=minioadmin
STORAGE_SECRET_KEY=minioadmin
STORAGE_BUCKET=qa-test-artifacts
STORAGE_REGION=us-east-1

# Security
JWT_SECRET_KEY=your-super-secret-jwt-key
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# API Server
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Application
APP_ENV=production
LOG_LEVEL=INFO
CORS_ORIGINS=["http://localhost:3000"]

# RQ Workers
RQ_QUEUE_NAME=default
RQ_WORKER_NAME=worker-1
```

### Docker Profiles

- **default**: Core services (postgres, redis, minio, api, workers)
- **proxy**: Includes nginx reverse proxy
- **metrics**: Includes metrics collection service
- **vnc**: Includes VNC-enabled workers

## 🏗️ Development

### Local Development Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Setup pre-commit hooks
pre-commit install

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Database Migrations

```bash
# Create a new migration
alembic revision -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Running Tests

```bash
# Install test dependencies
pip install -r requirements-test.txt

# Run unit tests
pytest tests/unit

# Run integration tests
pytest tests/integration

# Run all tests with coverage
pytest --cov=app --cov-report=html
```

## 🔍 Monitoring and Observability

### Structured Logging

All services use structured JSON logging with the following fields:

```json
{
  "timestamp": "2024-12-14T12:00:00Z",
  "level": "INFO",
  "service": "qa-test-execution",
  "message": "Test execution started",
  "context": {
    "tenant_id": "tenant-123",
    "user_id": "user-456",
    "test_run_id": "run-789"
  }
}
```

### Audit Events

All user actions and system events are automatically logged:

- User authentication and authorization
- Test specification CRUD operations
- Test execution lifecycle events
- Artifact access and modifications
- System configuration changes

### Performance Metrics

System collects performance metrics including:

- Request/response timing
- Resource utilization (CPU, memory, disk)
- Database query performance
- Job queue statistics
- Error rates and patterns

### Health Checks

```bash
# Application health
curl http://localhost:8080/health

# Database health
curl http://localhost:8080/api/v1/telemetry/health

# Individual service health
docker-compose ps
```

## 🚀 Deployment

### Production Deployment

1. **Configure Environment**
   ```bash
   cp docker/.env.template .env
   # Edit .env with production values
   ```

2. **Deploy Services**
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

3. **Run Migrations**
   ```bash
   docker-compose run --rm migration
   ```

4. **Verify Deployment**
   ```bash
   ./docker/manage.sh status
   ```

### Scaling

```bash
# Scale API servers
docker-compose up -d --scale api=3

# Scale workers
docker-compose up -d --scale worker=5

# Scale VNC workers
docker-compose up -d --scale vnc-worker=2
```

### Backup and Recovery

```bash
# Database backup
docker-compose exec postgres pg_dump -U qa_user qa_test_db > backup.sql

# MinIO backup
docker-compose exec minio mc mirror /data /backup

# Restore database
docker-compose exec -T postgres psql -U qa_user qa_test_db < backup.sql
```

## 🔒 Security

### Authentication and Authorization

- JWT-based authentication with configurable expiration
- Role-based access control (RBAC)
- Multi-tenant data isolation
- API rate limiting and request validation

### Data Protection

- Sensitive data redaction in logs
- Encrypted storage for artifacts
- Secure presigned URLs for artifact access
- Configurable data retention policies

### Network Security

- HTTPS/TLS encryption in production
- CORS configuration
- Network isolation between services
- Security headers via nginx

## 📖 API Reference

Complete API documentation is available at `/docs` when running the service. The API follows OpenAPI 3.0 specification and includes:

- Interactive documentation with Swagger UI
- Schema definitions and examples
- Authentication requirements
- Response codes and error handling

## 🛠️ Troubleshooting

### Common Issues

1. **Service Won't Start**
   ```bash
   # Check service logs
   ./docker/manage.sh logs api
   
   # Check dependencies
   docker-compose ps
   ```

2. **Database Connection Issues**
   ```bash
   # Wait for database to be ready
   docker-compose logs postgres
   
   # Test connection
   docker-compose exec postgres pg_isready
   ```

3. **VNC Connection Problems**
   ```bash
   # Check VNC worker logs
   ./docker/manage.sh logs vnc-worker
   
   # Verify VNC port is exposed
   netstat -an | grep 5900
   ```

4. **Performance Issues**
   ```bash
   # Check system metrics
   curl http://localhost:8080/api/v1/telemetry/health
   
   # Monitor resource usage
   docker stats
   ```

### Log Analysis

```bash
# View application logs
./docker/manage.sh logs

# Filter by service
./docker/manage.sh logs api

# Search for errors
docker-compose logs | grep ERROR

# Real-time monitoring
docker-compose logs -f --tail=100
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

### Code Style

- Follow PEP 8 for Python code
- Use type hints and docstrings
- Maintain test coverage above 80%
- Use conventional commit messages

## 📄 License

This project is licensed under the MIT License. See LICENSE file for details.

## 🆘 Support

- Documentation: See `/docs` endpoint
- Issues: GitHub Issues
- Discussions: GitHub Discussions