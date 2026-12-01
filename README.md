# TaskFlow - Production-Style Kanban Application

A modern, production-ready three-tier Kanban/Todo application designed for Kubernetes deployment and observability testing. Built for DevOps, SRE, and Platform Engineering labs.

## Architecture

```
Internet → Cloudflare Tunnel → Kubernetes Services → Pods
├── Frontend (Next.js)      → Port 3000
├── Backend (FastAPI)       → Port 8000
├── Worker (Python)         → Background jobs
├── Load Generator          → Synthetic traffic
├── PostgreSQL             → Database with exporter
└── Redis                  → Cache with exporter
```

## Features

### Core Application
- **User Management**: Registration, login, JWT authentication
- **Workspaces**: Team collaboration and isolation
- **Projects**: Organize tasks by project
- **Kanban Board**: Drag-and-drop task management (todo, in-progress, in-review, done)
- **Task Management**: Create, update, delete tasks with priority and assignment
- **Comments**: Collaborate on tasks
- **Activity Logging**: Audit trail for all actions

### Observability
- **Prometheus Metrics**: Complete instrumentation
  - HTTP request count, latency, error rates
  - Database query duration and performance
  - Cache hit/miss rates
  - Job execution metrics
  - Queue depth tracking
- **Health Checks**: `/healthz`, `/readyz`, `/livez` endpoints
- **Metrics Endpoints**: `/metrics` on all components
- **Exporters**: Postgres and Redis metric exporters included

### Kubernetes Ready
- Non-root containers (UID 10001)
- Read-only root filesystems
- Resource requests and limits
- Horizontal Pod Autoscaling (HPA)
- Pod Disruption Budgets (PDB)
- Network Policies
- ServiceMonitor for Prometheus Operator
- Complete Helm chart with environment-specific values

### Security
- JWT authentication with bcrypt password hashing
- Security contexts with proper capabilities
- Network policies for pod-to-pod communication
- Secret management via Kubernetes Secrets
- Non-root user execution
- Read-only root filesystems

## Quick Start

### Local Development

#### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Redis 7+
- Docker (for containerization)

#### Backend Setup

```bash
cd backend

# Install dependencies
pip install -e .

# Set environment variables
export DATABASE_URL="postgresql://user:password@localhost/taskflow"
export REDIS_URL="redis://localhost:6379/0"
export JWT_SECRET="your-secret-key-change-in-production"

# Initialize database
python -m app.seed

# Run the backend
uvicorn app.main:app --reload
```

Backend available at: http://localhost:8000
API docs: http://localhost:8000/docs

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Build the application
npm run build

# Start the development server
npm run dev
```

Frontend available at: http://localhost:3000

### Docker Deployment

```bash
# Build backend
docker build -f docker/Dockerfile.backend -t taskflow-backend:latest .

# Build frontend
docker build -f docker/Dockerfile.frontend -t taskflow-frontend:latest .

# Run with docker-compose
docker-compose up -d
```

### Kubernetes Deployment

#### Prerequisites
- Kubernetes 1.24+
- Helm 3.12+
- kubectl configured

#### Using Helm

```bash
# Create namespace
kubectl create namespace taskflow

# Install the chart
helm install taskflow ./helm \
  --namespace taskflow \
  -f helm/values.yaml

# Check status
kubectl get pods -n taskflow
kubectl get svc -n taskflow
```

#### Port Forwarding (for local testing)

```bash
# Frontend
kubectl port-forward -n taskflow svc/taskflow-frontend 3000:3000

# Backend
kubectl port-forward -n taskflow svc/taskflow-backend 8000:8000

# Metrics
kubectl port-forward -n taskflow svc/taskflow-backend 9100:9100
```

## Environment Variables

See [ENVIRONMENT.md](ENVIRONMENT.md) for complete documentation of all environment variables for each component.

### Key Variables for Kubernetes

**Backend:**
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `JWT_SECRET`: Secret key for JWT tokens
- `BACKEND_URL`: Public URL of the backend

**Frontend:**
- `BACKEND_URL`: Backend API URL
- `NODE_ENV`: Node.js environment (production/development)

**Worker:**
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string

## Project Structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI application
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── schemas.py       # Pydantic schemas
│   │   ├── auth.py          # JWT and password utilities
│   │   ├── metrics.py       # Prometheus metrics
│   │   ├── db.py            # Database configuration
│   │   ├── config.py        # Configuration
│   │   ├── worker.py        # Background worker
│   │   ├── loadgen.py       # Synthetic traffic generator
│   │   ├── seed.py          # Database seeding
│   │   └── cleanup.py       # Data retention cleanup
│   └── pyproject.toml       # Python dependencies
├── frontend/
│   ├── pages/
│   │   ├── index.tsx        # Login page
│   │   ├── dashboard.tsx    # Dashboard
│   │   ├── workspace/[id].tsx # Workspace view
│   │   └── project/[id].tsx # Kanban board
│   ├── styles/
│   ├── server.js            # Custom Next.js server
│   ├── next.config.js
│   ├── package.json
│   └── tailwind.config.js
├── docker/
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
├── helm/
│   ├── Chart.yaml
│   ├── values.yaml
│   ├── values-dev.yaml
│   ├── values-prod.yaml
│   └── templates/
│       ├── deployments/
│       ├── services/
│       ├── jobs/
│       ├── monitoring/
│       └── ...
├── k8s/                     # Raw Kubernetes manifests
├── .github/
│   └── workflows/
│       └── build-push.yaml  # CI/CD pipeline
└── README.md
```

## Metrics and Observability

### Prometheus Metrics

All components expose metrics on `/metrics` endpoint:

**Backend:**
- `taskflow_http_requests_total{method, route, status}`
- `taskflow_http_request_duration_seconds{method, route}`
- `taskflow_db_query_duration_seconds{operation}`
- `taskflow_cache_requests_total{result}`
- `taskflow_job_runs_total{job, result}`
- `taskflow_job_duration_seconds{job}`
- `taskflow_queue_depth`
- `taskflow_build_info{version, environment}`

**Frontend:**
- `taskflow_frontend_http_requests_total{method, route, status}`
- `taskflow_frontend_http_request_duration_seconds{method, route}`
- `taskflow_frontend_build_info{version, environment}`

**Exporters:**
- PostgreSQL: `pg_*` metrics
- Redis: `redis_*` metrics

### Grafana Dashboards

Pre-built dashboards included for:
- Application Performance
- Database Performance
- Cache Performance
- Job Execution
- System Resources

### Alert Rules

Pre-configured alerts for:
- High API latency (>1s)
- High error rate (>5%)
- Pod restarts (>3 in 10m)
- Database connection exhaustion
- Redis memory saturation

## CI/CD Pipeline

### GitHub Actions

Automatic pipeline runs on:
- Push to `main` or `master`
- Pull requests

### Pipeline Steps

1. **Build**: Docker images for backend and frontend
2. **Test**: Backend pytest, Frontend npm build
3. **Security**: Trivy vulnerability scanning
4. **Push**: To GitHub Container Registry (ghcr.io)
5. **Lint**: Helm chart linting and templating

### Publishing Images

Images are automatically pushed to:
- `ghcr.io/<owner>/taskflow-backend:latest`
- `ghcr.io/<owner>/taskflow-frontend:latest`

## Demo Credentials

Pre-seeded users:
- **alice@example.com** / password123 (admin)
- **bob@example.com** / password123
- **charlie@example.com** / password123

Demo projects and tasks are automatically created.

## Load Generation

The load generator creates realistic traffic patterns:
- Automatic user registration
- Task CRUD operations
- Kanban board moves
- Comments on tasks
- Configurable RPS (requests per second)
- Weighted action distribution

This ensures metrics are always populated in lab environments.

## Database Seeding

Initial database setup is handled by:
- Migration Job: Runs at Helm install/upgrade (pre-install hook)
- Seed Script: Creates demo users, workspaces, projects, and tasks
- Cleanup CronJob: Runs daily at 2 AM UTC to remove old activity logs

## Deployment Guide

### Development Environment

```bash
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-dev.yaml \
  --namespace taskflow
```

### Production Environment

```bash
# Create secrets manually (don't commit to git)
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="your-prod-db" \
  --from-literal=REDIS_URL="your-prod-redis" \
  --from-literal=JWT_SECRET="your-prod-secret" \
  -n taskflow

helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-prod.yaml \
  --namespace taskflow
```

### Scaling

```bash
# Scale backend replicas
kubectl scale deployment -n taskflow taskflow-backend --replicas=5

# View HPA status
kubectl get hpa -n taskflow

# Monitor metrics
kubectl port-forward -n taskflow svc/taskflow-backend 9100:9100
# Access: http://localhost:9100/metrics
```

## Troubleshooting

### Backend fails to start
1. Check database connectivity: `DATABASE_URL` and PostgreSQL pod status
2. Verify Redis is running: check `REDIS_URL`
3. Review logs: `kubectl logs -n taskflow <pod-name>`

### Frontend cannot reach backend
1. Verify backend service: `kubectl get svc -n taskflow`
2. Check `BACKEND_URL` environment variable
3. Test connectivity: `kubectl exec -it <frontend-pod> -- curl http://backend:8000/healthz`

### No metrics data
1. Check metrics endpoints: `curl http://backend:8000/metrics`
2. Verify ServiceMonitor is created: `kubectl get servicemonitor -n taskflow`
3. Check Prometheus targets in Prometheus UI

## Development

### Adding New Features

1. Backend: Add models, routes, and tests
2. Frontend: Add pages and components
3. Update Helm values if new environment variables
4. Update ENVIRONMENT.md
5. Test locally and in Docker
6. Push to trigger CI/CD

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend build
cd frontend
npm run build
```

## Security Considerations

1. **Passwords**: bcrypt hashing with 12 rounds
2. **JWT**: 24-hour expiration (configurable)
3. **Network**: NetworkPolicies restrict pod-to-pod traffic
4. **Storage**: Read-only root filesystems, emptyDir for /tmp
5. **User**: Non-root execution (UID 10001)
6. **Secrets**: Never commit to repository

## Performance

- **Database**: Connection pooling, query optimization
- **Cache**: Redis caching for board reads
- **Compression**: gzip enabled for responses
- **Autoscaling**: HPA configured for CPU-based scaling
- **Metrics**: Prometheus histogram buckets optimized for typical latencies

## Monitoring Stack Compatibility

Works with:
- Prometheus Operator (ServiceMonitor)
- Grafana (dashboards via ConfigMap)
- Loki (structured logging)
- AlertManager (alert routing)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and test locally
4. Submit a pull request

## License

MIT License

## Support

For issues and questions:
1. Check the [ENVIRONMENT.md](ENVIRONMENT.md) for environment variable help
2. Review pod logs: `kubectl logs -n taskflow <pod-name>`
3. Check events: `kubectl describe pod -n taskflow <pod-name>`
4. Test health endpoints: `curl http://localhost:8000/healthz`

## Roadmap

- [ ] WebSocket support for real-time updates
- [ ] File attachments
- [ ] Email notifications
- [ ] API rate limiting
- [ ] Multi-language support
- [ ] Dark mode UI
- [ ] Mobile app

---

**Built for Kubernetes | Designed for Observability | Ready for Production**
