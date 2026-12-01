# Environment Variables Documentation

## Overview
This document outlines all environment variables required for running TaskFlow components in Kubernetes.

## Backend API

### Required Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `DATABASE_URL` | String | None | PostgreSQL connection string: `postgresql://user:password@host:port/dbname` |
| `REDIS_URL` | String | None | Redis connection string: `redis://host:port/0` |
| `JWT_SECRET` | String | None | Secret key for JWT token signing (min 32 chars recommended) |
| `APP_VERSION` | String | 0.1.0 | Application version for metrics and logging |
| `BACKEND_URL` | String | http://localhost:8000 | Public URL of the backend (for CORS and documentation) |

### Optional Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ENVIRONMENT` | String | development | Deployment environment (development, staging, production) |
| `DEBUG` | Boolean | False | Enable debug mode |
| `ENABLE_DEBUG_ENDPOINTS` | Boolean | False | Enable debug endpoints (/debug/slow, /debug/error) |
| `JWT_ALGORITHM` | String | HS256 | JWT signing algorithm |
| `JWT_EXPIRATION_HOURS` | Integer | 24 | JWT token expiration time in hours |

### Kubernetes Secret Configuration

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: taskflow-backend-secrets
type: Opaque
stringData:
  DATABASE_URL: "postgresql://taskflow:taskflow@postgres:5432/taskflow"
  REDIS_URL: "redis://redis:6379/0"
  JWT_SECRET: "your-super-secret-key-change-in-production"
```

## Frontend Application

### Required Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `BACKEND_URL` | String | http://localhost:8000 | Backend API URL for server-side requests |
| `NODE_ENV` | String | production | Node.js environment (production, development) |
| `PORT` | Integer | 3000 | Port for the Next.js server |

### Optional Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | String | /api | Public API endpoint (browser-side, overridden by BACKEND_URL server-side) |
| `NEXT_TELEMETRY_DISABLED` | Boolean | 1 | Disable Next.js telemetry |

### Kubernetes ConfigMap Configuration

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: taskflow-frontend-config
data:
  BACKEND_URL: "http://backend:8000"
  NODE_ENV: "production"
```

## Worker Service

### Required Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `DATABASE_URL` | String | None | PostgreSQL connection string |
| `REDIS_URL` | String | None | Redis connection string |
| `APP_VERSION` | String | 0.1.0 | Application version for metrics |

### Optional Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ENVIRONMENT` | String | production | Deployment environment |
| `DEBUG` | Boolean | False | Enable debug logging |

## Load Generator

### Required Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `BACKEND_URL` | String | http://backend:8000 | Backend API URL to target |
| `APP_VERSION` | String | 0.1.0 | Application version for metrics |

### Optional Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `TARGET_RPS` | Integer | 20 | Target requests per second |
| `ERROR_RATE` | Float | 0.05 | Percentage of requests that fail (0.0-1.0) |
| `DEBUG` | Boolean | False | Enable debug logging |

## PostgreSQL Database

### Required Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `POSTGRES_USER` | String | taskflow | Database user |
| `POSTGRES_PASSWORD` | String | taskflow | Database password |
| `POSTGRES_DB` | String | taskflow | Database name |

### Optional Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `PGDATA` | String | /var/lib/postgresql/data | PostgreSQL data directory |
| `POSTGRES_INITDB_ARGS` | String | | Additional arguments for initdb |

### Kubernetes Secret for Database

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: taskflow-postgres-credentials
type: Opaque
stringData:
  POSTGRES_USER: "taskflow"
  POSTGRES_PASSWORD: "secure-password-here"
  POSTGRES_DB: "taskflow"
```

## Redis Cache

### Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `REDIS_PORT` | Integer | 6379 | Redis port |
| `REDIS_PASSWORD` | String | (none) | Redis password (if authentication enabled) |

### Configuration via Command Args

```yaml
args:
  - "--maxmemory"
  - "256mb"
  - "--maxmemory-policy"
  - "allkeys-lru"
  - "--requirepass"
  - "redis-password"
```

## Kubernetes Deployment: Complete Example

### Backend Deployment with All Secrets

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: taskflow-backend
spec:
  template:
    spec:
      containers:
      - name: backend
        image: ghcr.io/mdraju/taskflow-backend:latest
        env:
        # From ConfigMap
        - name: BACKEND_URL
          valueFrom:
            configMapKeyRef:
              name: taskflow-backend-config
              key: BACKEND_URL
        - name: APP_VERSION
          valueFrom:
            configMapKeyRef:
              name: taskflow-backend-config
              key: APP_VERSION
        # From Secrets
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: taskflow-backend-secrets
              key: DATABASE_URL
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: taskflow-backend-secrets
              key: REDIS_URL
        - name: JWT_SECRET
          valueFrom:
            secretKeyRef:
              name: taskflow-backend-secrets
              key: JWT_SECRET
```

### Frontend Deployment with Environment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: taskflow-frontend
spec:
  template:
    spec:
      containers:
      - name: frontend
        image: ghcr.io/mdraju/taskflow-frontend:latest
        env:
        - name: BACKEND_URL
          value: "http://backend:8000"
        - name: NODE_ENV
          value: "production"
        - name: PORT
          value: "3000"
```

## Helm Values Configuration

### values.yaml

```yaml
backend:
  env:
    DATABASE_URL: "postgresql://taskflow:taskflow@postgres:5432/taskflow"
    REDIS_URL: "redis://redis:6379/0"
    JWT_SECRET: "change-me-in-production"
    APP_VERSION: "0.1.0"
    BACKEND_URL: "http://backend:8000"
    ENVIRONMENT: "production"
    DEBUG: "false"

frontend:
  env:
    BACKEND_URL: "http://backend:8000"
    NODE_ENV: "production"

worker:
  env:
    DATABASE_URL: "postgresql://taskflow:taskflow@postgres:5432/taskflow"
    REDIS_URL: "redis://redis:6379/0"
    APP_VERSION: "0.1.0"
    ENVIRONMENT: "production"

loadgen:
  env:
    BACKEND_URL: "http://backend:8000"
    APP_VERSION: "0.1.0"
```

### Environment-Specific Values (values-prod.yaml)

```yaml
backend:
  replicaCount: 3
  autoscaling:
    enabled: true
    minReplicas: 3
    maxReplicas: 10
  env:
    ENVIRONMENT: "production"
    DEBUG: "false"
    ENABLE_DEBUG_ENDPOINTS: "false"

frontend:
  replicaCount: 3
  autoscaling:
    enabled: true

postgres:
  storage:
    size: 100Gi

redis:
  args:
    - "--maxmemory"
    - "1gb"
    - "--appendonly"
    - "yes"

loadgen:
  enabled: false
```

## Deployment Instructions

### Using Helm

```bash
# Development deployment
helm install taskflow ./helm -f helm/values.yaml -f helm/values-dev.yaml

# Production deployment
helm install taskflow ./helm -f helm/values.yaml -f helm/values-prod.yaml

# Update secrets
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="your-prod-db-url" \
  --from-literal=REDIS_URL="your-prod-redis-url" \
  --from-literal=JWT_SECRET="your-prod-jwt-secret" \
  -o yaml | kubectl apply -f -
```

### Using kubectl

```bash
# Apply ConfigMaps
kubectl apply -f k8s/configmaps.yaml

# Apply Secrets (create these manually in production!)
kubectl apply -f k8s/secrets.yaml

# Deploy all components
kubectl apply -f k8s/
```

## Security Best Practices

1. **Never commit secrets** - Use Kubernetes Secrets or external secret managers
2. **Use strong JWT_SECRET** - Minimum 32 characters, random and unique
3. **Rotate credentials regularly** - Especially database and JWT secrets
4. **Use TLS/HTTPS** - Configure Cloudflare tunnel or ingress for HTTPS
5. **Environment-specific values** - Keep dev, test, and prod values separate
6. **Non-root containers** - All containers run as UID 10001
7. **Read-only filesystem** - Containers have read-only root filesystems
8. **Resource limits** - All containers have CPU and memory limits

## Monitoring

### Metrics Ports

- Backend: `9100`
- Frontend: `9101`
- Worker: `9100`
- Postgres Exporter: `9187`
- Redis Exporter: `9121`

### Health Endpoints

All components expose these endpoints:
- `/healthz` - Basic health check
- `/readyz` - Readiness probe
- `/livez` - Liveness probe
- `/metrics` - Prometheus metrics (backend/frontend/worker)

## Troubleshooting

### Backend fails to start
- Check `DATABASE_URL` connection string
- Ensure Redis is accessible at `REDIS_URL`
- Verify `JWT_SECRET` is set

### Frontend cannot reach backend
- Verify `BACKEND_URL` environment variable
- Check network policies allow egress to backend
- Ensure backend service is accessible from frontend pods

### Worker cannot process jobs
- Check `DATABASE_URL` and `REDIS_URL`
- Verify Redis queue is accessible
- Check logs for specific job failures

