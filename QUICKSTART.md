# TaskFlow - Quick Start Guide

## Overview

TaskFlow is a production-ready three-tier Kanban application designed for Kubernetes deployment and observability testing. This guide will help you get started quickly.

## Prerequisites

- Docker & Docker Compose (for local development)
- OR Kubernetes 1.24+ and Helm 3.12+ (for K8s deployment)
- Python 3.11+ (for local backend development)
- Node.js 20+ (for local frontend development)

## Option 1: Docker Compose (Easiest)

Start the entire stack locally with one command:

```bash
make docker-up
```

This starts:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000 (docs: http://localhost:8000/docs)
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin)
- PostgreSQL, Redis, Worker, Load Generator, and Exporters

### Demo Credentials
```
Email: alice@example.com
Password: password123
```

### View Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f worker
```

### Stop Everything
```bash
make docker-down
```

## Option 2: Kubernetes Deployment

### Prerequisites
- Kubernetes cluster running (minikube, kind, AKS, etc.)
- kubectl configured
- Helm 3.12+

### Quick Deploy

```bash
# Install the Helm chart
make helm-install

# Check deployment status
kubectl get pods -n taskflow
kubectl get svc -n taskflow

# Port forward to access locally
kubectl port-forward -n taskflow svc/taskflow-frontend 3000:3000
kubectl port-forward -n taskflow svc/taskflow-backend 8000:8000
```

Then access:
- Frontend: http://localhost:3000
- Backend: http://localhost:8000

### Production Deployment

```bash
# Create secrets (don't commit these to git!)
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="your-prod-db-url" \
  --from-literal=REDIS_URL="your-prod-redis-url" \
  --from-literal=JWT_SECRET="your-prod-jwt-secret" \
  -n taskflow

# Install with production values
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-prod.yaml \
  --namespace taskflow \
  --create-namespace
```

## Option 3: Local Development

### Backend

```bash
# Terminal 1: Start backend
cd backend
pip install -e .
export DATABASE_URL="postgresql://taskflow:taskflow@localhost/taskflow"
export REDIS_URL="redis://localhost:6379/0"
export JWT_SECRET="dev-secret"
python -m app.seed  # Initialize database
uvicorn app.main:app --reload
```

Backend available at: http://localhost:8000

### Frontend

```bash
# Terminal 2: Start frontend
cd frontend
npm install
npm run dev
```

Frontend available at: http://localhost:3000

### Database & Cache

```bash
# Terminal 3: Start PostgreSQL and Redis (using Docker)
docker run -d --name postgres -e POSTGRES_PASSWORD=taskflow postgres:15-alpine
docker run -d --name redis redis:7-alpine
```

## Key Environment Variables

### Backend
```bash
DATABASE_URL=postgresql://user:pass@host/dbname
REDIS_URL=redis://host:6379/0
JWT_SECRET=your-secret-key
BACKEND_URL=http://localhost:8000
```

### Frontend
```bash
BACKEND_URL=http://localhost:8000
NODE_ENV=production
```

See [ENVIRONMENT.md](ENVIRONMENT.md) for complete documentation.

## Docker Image Building & Publishing

### Build Images

```bash
make docker-build
```

Produces:
- `taskflow-backend:latest`
- `taskflow-frontend:latest`

### Push to GitHub Registry

```bash
# Requires GITHUB_REPOSITORY_OWNER env var
make docker-push
```

Pushes to:
- `ghcr.io/<owner>/taskflow-backend:latest`
- `ghcr.io/<owner>/taskflow-frontend:latest`

Automatic pushing via GitHub Actions on push to `main`/`master`.

## Useful Commands

### Docker Compose
```bash
make docker-up         # Start stack
make docker-down       # Stop stack
make docker-build      # Build images
make docker-push       # Push to registry
```

### Local Development
```bash
make local-backend     # Run backend locally
make local-frontend    # Run frontend locally
make build             # Build both components
make test              # Run tests
```

### Kubernetes
```bash
make helm-lint         # Validate Helm chart
make helm-install      # Install to cluster
make helm-uninstall    # Remove from cluster
```

### Utilities
```bash
make help              # Show all commands
make clean             # Clean build artifacts
```

## Monitoring & Observability

### Metrics Endpoints
- Backend: `http://localhost:8000/metrics`
- Frontend: `http://localhost:3000/metrics`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`

### Health Checks
```bash
# Backend health
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
curl http://localhost:8000/livez

# Frontend health
curl http://localhost:3000/healthz
curl http://localhost:3000/readyz
curl http://localhost:3000/livez
```

### View Application Logs

**Docker Compose:**
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f worker
```

**Kubernetes:**
```bash
kubectl logs -f deployment/taskflow-backend -n taskflow
kubectl logs -f deployment/taskflow-frontend -n taskflow
kubectl logs -f deployment/taskflow-worker -n taskflow
```

## Load Testing

The load generator automatically creates realistic traffic patterns:
- User registration and login
- Task creation and updates
- Kanban board interactions
- Comments on tasks

Located in `backend/app/loadgen.py`

**Docker Compose**: Automatically runs with `make docker-up`

**Kubernetes**: Enabled in dev deployment, disable in prod by setting `loadgen.enabled: false`

## Project Structure

```
taskflow/
├── backend/              # FastAPI application
│   ├── app/
│   │   ├── main.py      # API & routes
│   │   ├── models.py    # Database models
│   │   ├── auth.py      # JWT & passwords
│   │   ├── metrics.py   # Prometheus metrics
│   │   ├── worker.py    # Background jobs
│   │   └── loadgen.py   # Load generation
│   └── pyproject.toml
├── frontend/             # Next.js application
│   ├── pages/
│   ├── server.js        # Custom server with metrics
│   └── package.json
├── docker/               # Dockerfiles
├── helm/                 # Kubernetes Helm chart
├── monitoring/           # Prometheus & Grafana configs
├── .github/workflows/    # CI/CD pipelines
├── docker-compose.yaml   # Local development
├── Makefile             # Convenient commands
└── README.md            # Full documentation
```

## Troubleshooting

### Cannot connect to database
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Check connection
psql postgresql://taskflow:taskflow@localhost/taskflow
```

### Frontend cannot reach backend
```bash
# Check BACKEND_URL is correct
curl http://backend:8000/healthz

# Check network connectivity
kubectl exec -it <frontend-pod> -- curl http://backend:8000/healthz
```

### No metrics data
```bash
# Check metrics endpoint
curl http://localhost:8000/metrics

# Check Prometheus targets
# Visit http://localhost:9090/targets
```

### Tests failing
```bash
cd backend
pytest tests/ -v
```

## Next Steps

1. **Explore the UI**: Navigate through the Kanban board at http://localhost:3000
2. **Review metrics**: Check Grafana dashboard at http://localhost:3001
3. **Study the code**: Read through the backend models and routes
4. **Deploy to K8s**: Try `make helm-install` to deploy to Kubernetes
5. **Read full docs**: See [README.md](README.md) for complete documentation

## Common Tasks

### Add new task via API
```bash
curl -X POST http://localhost:8000/api/projects/{project_id}/tasks \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "New Task",
    "description": "Task description",
    "priority": "high"
  }'
```

### View API documentation
Navigate to: http://localhost:8000/docs

### Scale Kubernetes deployment
```bash
kubectl scale deployment taskflow-backend --replicas=5 -n taskflow
```

### Check database contents
```bash
# Docker Compose
docker exec -it taskflow-postgres psql -U taskflow -d taskflow

# SQL query
SELECT * FROM tasks LIMIT 10;
```

## Support

- **Full Documentation**: See [README.md](README.md)
- **Environment Variables**: See [ENVIRONMENT.md](ENVIRONMENT.md)
- **API Docs**: http://localhost:8000/docs
- **Issues**: Check logs and health endpoints

---

**Get started now**: `make docker-up` ⚡
