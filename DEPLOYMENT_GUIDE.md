# TaskFlow - Kubernetes Deployment Guide

This guide covers deploying TaskFlow to Kubernetes using Helm.

## Prerequisites

- Kubernetes cluster 1.24+ running
- kubectl configured
- Helm 3.12+ installed
- Docker images pushed to container registry (GitHub Container Registry or similar)

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                  Kubernetes Cluster                 │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ┌──────────────────┐  ┌──────────────────┐         │
│  │  Frontend (3x)   │  │  Backend (3x)    │         │
│  │  Port: 3000      │  │  Port: 8000      │         │
│  │  Metrics: 9101   │  │  Metrics: 9100   │         │
│  └────────┬─────────┘  └────────┬─────────┘         │
│           │                     │                   │
│  ┌────────────────────────────────────────┐         │
│  │          Worker Deployment (2x)        │         │
│  │      Background Job Processing         │         │
│  │        Metrics: 9100                   │         │
│  └────────────────────────────────────────┘         │
│           │                     │                   │
│  ┌────────────────────────────────────────┐         │
│  │          Postgres StatefulSet          │         │
│  │      Database: 5432                    │         │
│  │      Exporter: 9187                    │         │
│  └────────────────────────────────────────┘         │
│           │                                         │
│  ┌────────────────────────────────────────┐         │
│  │          Redis StatefulSet             │         │
│  │      Cache: 6379                       │         │
│  │      Exporter: 9121                    │         │
│  └────────────────────────────────────────┘         │
│                                                      │
└─────────────────────────────────────────────────────┘
```

## Component Details

### Frontend
- **Replicas**: Dev: 1, Prod: 3
- **Port**: 3000 (HTTP)
- **Metrics Port**: 9101
- **Image**: `ghcr.io/owner/taskflow-frontend:latest`
- **Environment**: `BACKEND_URL`, `NODE_ENV`

### Backend API
- **Replicas**: Dev: 1, Prod: 3+
- **Port**: 8000 (HTTP)
- **Metrics Port**: 9100
- **Image**: `ghcr.io/owner/taskflow-backend:latest`
- **Environment**: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`
- **HPA**: Enabled in production (3-15 replicas)

### Worker
- **Replicas**: Dev: 1, Prod: 3
- **Metrics Port**: 9100
- **Image**: `ghcr.io/owner/taskflow-backend:latest`
- **Command**: `python -m app.worker`
- **Purpose**: Background jobs, task queue processing

### Load Generator
- **Replicas**: Dev: 1, Prod: 0 (disabled)
- **Metrics Port**: 9101
- **Purpose**: Synthetic traffic for realistic metrics
- **Configurable**: Target RPS

### Database (PostgreSQL)
- **Storage**: Dev: 2Gi, Prod: 100Gi
- **Port**: 5432
- **Exporter**: 9187
- **User**: taskflow
- **Init**: Via migration Job

### Cache (Redis)
- **Storage**: Dev: 1Gi, Prod: 10Gi
- **Port**: 6379
- **Exporter**: 9121
- **Max Memory**: Dev: 256MB, Prod: 5GB

## Deployment Scenarios

### 1. Development Environment

```bash
# Create namespace
kubectl create namespace taskflow-dev

# Create secrets (dev values, can be simple)
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="postgresql://taskflow:taskflow@postgres:5432/taskflow" \
  --from-literal=REDIS_URL="redis://redis:6379/0" \
  --from-literal=JWT_SECRET="dev-secret-key" \
  -n taskflow-dev

# Install Helm chart with dev values
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-dev.yaml \
  --namespace taskflow-dev

# Monitor installation
kubectl get pods -n taskflow-dev -w
kubectl get svc -n taskflow-dev
```

### 2. Staging Environment

```bash
# Create namespace
kubectl create namespace taskflow-staging

# Create secrets (staging values, should be more secure)
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="postgresql://taskflow:$(openssl rand -base64 12)@postgres-staging:5432/taskflow" \
  --from-literal=REDIS_URL="redis://redis-staging:6379/0" \
  --from-literal=JWT_SECRET="$(openssl rand -base64 32)" \
  -n taskflow-staging

# Install with standard values
helm install taskflow ./helm \
  -f helm/values.yaml \
  --namespace taskflow-staging
```

### 3. Production Environment

```bash
# Create namespace
kubectl create namespace taskflow-prod

# Create secrets SECURELY (use external secret management in production)
# Option 1: AWS Secrets Manager / Azure Key Vault / Google Secret Manager
# Option 2: Sealed Secrets / External Secrets Operator
kubectl create secret generic taskflow-backend-secrets \
  --from-literal=DATABASE_URL="$(aws secretsmanager get-secret-value --secret-id taskflow-db-url --query SecretString --output text)" \
  --from-literal=REDIS_URL="$(aws secretsmanager get-secret-value --secret-id taskflow-redis-url --query SecretString --output text)" \
  --from-literal=JWT_SECRET="$(aws secretsmanager get-secret-value --secret-id taskflow-jwt-secret --query SecretString --output text)" \
  -n taskflow-prod

# Install with production values
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-prod.yaml \
  --namespace taskflow-prod \
  --wait

# Wait for all pods to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=taskflow -n taskflow-prod --timeout=300s
```

## Helm Values Customization

### Key Configuration Points

**Container Registry**
```yaml
global:
  imageRegistry: ghcr.io
  imageTag: latest
```

**Replicas**
```yaml
frontend:
  replicaCount: 3

backend:
  replicaCount: 3

worker:
  replicaCount: 2
```

**Resource Limits**
```yaml
backend:
  resources:
    requests:
      cpu: 500m
      memory: 512Mi
    limits:
      cpu: 2000m
      memory: 1Gi
```

**Autoscaling**
```yaml
backend:
  autoscaling:
    enabled: true
    minReplicas: 3
    maxReplicas: 15
    targetCPUUtilizationPercentage: 70
```

**Storage**
```yaml
postgres:
  storage:
    size: 100Gi
    storageClassName: fast-ssd

redis:
  storage:
    size: 10Gi
    storageClassName: fast-ssd
```

## Post-Deployment Verification

### Check Pod Status

```bash
# List all pods
kubectl get pods -n taskflow

# Check pod details
kubectl describe pod <pod-name> -n taskflow

# View logs
kubectl logs -f deployment/taskflow-backend -n taskflow
```

### Verify Services

```bash
# List services
kubectl get svc -n taskflow

# Test service connectivity
kubectl run -it --rm debug --image=alpine --restart=Never -- sh
# Inside pod:
wget http://taskflow-backend:8000/healthz
```

### Check Database Migration

```bash
# Verify migration job completed
kubectl get jobs -n taskflow
kubectl logs -f job/taskflow-migration -n taskflow

# Check database contents
kubectl exec -it statefulset/taskflow-postgres -n taskflow -- psql -U taskflow -d taskflow -c "SELECT COUNT(*) FROM users;"
```

### Access Services

```bash
# Frontend
kubectl port-forward svc/taskflow-frontend 3000:3000 -n taskflow
# Access: http://localhost:3000

# Backend API
kubectl port-forward svc/taskflow-backend 8000:8000 -n taskflow
# Access: http://localhost:8000/docs

# Prometheus (if available)
kubectl port-forward svc/prometheus 9090:9090 -n monitoring
# Access: http://localhost:9090

# Grafana (if available)
kubectl port-forward svc/grafana 3000:3000 -n monitoring
# Access: http://localhost:3000 (admin/admin)
```

## Scaling

### Manual Scaling

```bash
# Scale backend replicas
kubectl scale deployment taskflow-backend --replicas=5 -n taskflow

# Scale worker replicas
kubectl scale deployment taskflow-worker --replicas=4 -n taskflow
```

### Autoscaling

HPA is configured automatically for production deployments:

```bash
# View HPA status
kubectl get hpa -n taskflow

# Monitor HPA activity
kubectl get hpa taskflow-backend -n taskflow -w

# Edit HPA values
helm upgrade taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-prod.yaml \
  --set backend.autoscaling.maxReplicas=20 \
  -n taskflow
```

## Upgrading

### Update Application

```bash
# Pull latest image
docker pull ghcr.io/owner/taskflow-backend:latest

# Upgrade Helm chart
helm upgrade taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-prod.yaml \
  -n taskflow \
  --wait

# Check rollout status
kubectl rollout status deployment/taskflow-backend -n taskflow
```

### Rollback if Needed

```bash
# View release history
helm history taskflow -n taskflow

# Rollback to previous version
helm rollback taskflow 1 -n taskflow
```

## Monitoring Setup

### ServiceMonitor Integration

If using Prometheus Operator:

```yaml
# Already configured in Helm chart
# Automatically created ServiceMonitor for Prometheus scraping
kubectl get servicemonitor -n taskflow
```

### Manual Prometheus Configuration

Add to prometheus.yaml:

```yaml
scrape_configs:
  - job_name: 'taskflow'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - taskflow
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        action: replace
        target_label: __metrics_path__
        regex: (.+)
      - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
        action: replace
        regex: ([^:]+)(?::\d+)?;(\d+)
        replacement: $1:$2
        target_label: __address__
```

## Networking & Ingress

### Cloudflare Tunnel (Recommended)

```bash
# Install cloudflared in cluster
# (Already configured in Helm chart)

# Frontend exposed at: https://your-domain.com
# Backend exposed at: https://api.your-domain.com
```

### Traditional Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: taskflow
  namespace: taskflow
spec:
  ingressClassName: nginx
  rules:
    - host: taskflow.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: taskflow-frontend
                port:
                  number: 3000
    - host: api.taskflow.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: taskflow-backend
                port:
                  number: 8000
```

## Security Best Practices

### Secrets Management

```bash
# Option 1: Sealed Secrets
# Install sealed-secrets controller first
helm repo add sealed-secrets https://bitnami-labs.github.io/sealed-secrets

# Option 2: External Secrets Operator
# Integrates with AWS Secrets Manager, Azure Key Vault, etc.
helm repo add external-secrets https://charts.external-secrets.io
```

### Network Policies

Already configured in Helm chart:

```bash
# View network policies
kubectl get networkpolicies -n taskflow
```

### Pod Security Standards

```bash
# Label namespace for pod security
kubectl label namespace taskflow pod-security.kubernetes.io/enforce=restricted
```

## Troubleshooting

### Pods not starting

```bash
# Check pod events
kubectl describe pod <pod-name> -n taskflow

# Check image pull
kubectl get events -n taskflow | grep -i pull

# Check resource availability
kubectl top nodes
kubectl describe node <node-name>
```

### Database connection issues

```bash
# Test postgres connectivity
kubectl run -it --rm debug --image=postgres:15 --restart=Never -- \
  psql postgresql://taskflow:taskflow@taskflow-postgres:5432/taskflow

# Check postgres logs
kubectl logs -f statefulset/taskflow-postgres -n taskflow
```

### Metrics not appearing

```bash
# Check if metrics endpoints are accessible
kubectl exec -it <pod-name> -n taskflow -- curl localhost:9100/metrics

# Check ServiceMonitor
kubectl get servicemonitor -n taskflow
kubectl describe servicemonitor taskflow -n taskflow
```

## Maintenance

### Cleanup Old Data

```bash
# Cleanup CronJob runs automatically daily at 2 AM UTC
# To run manually:
kubectl create job --from=cronjob/taskflow-cleanup taskflow-cleanup-manual -n taskflow
```

### Database Backup

```bash
# Create backup
kubectl exec statefulset/taskflow-postgres -n taskflow -- \
  pg_dump -U taskflow taskflow > taskflow-backup.sql

# Restore from backup
kubectl exec -i statefulset/taskflow-postgres -n taskflow -- \
  psql -U taskflow taskflow < taskflow-backup.sql
```

### View Storage Usage

```bash
# Check PVC usage
kubectl get pvc -n taskflow
kubectl describe pvc <pvc-name> -n taskflow
```

## Uninstallation

```bash
# Delete Helm release
helm uninstall taskflow -n taskflow

# Delete namespace
kubectl delete namespace taskflow

# Optional: Clean up persistent volumes
kubectl delete pv <pv-name>
```

---

For complete environment variable documentation, see [ENVIRONMENT.md](ENVIRONMENT.md).
For quick start instructions, see [QUICKSTART.md](QUICKSTART.md).
