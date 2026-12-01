.PHONY: help build build-backend build-frontend docker-build docker-push docker-up docker-down local-backend local-frontend helm-install helm-uninstall helm-lint test clean

help:
	@echo "TaskFlow - Production Kanban Application"
	@echo ""
	@echo "Available targets:"
	@echo "  build                 - Build both backend and frontend"
	@echo "  build-backend         - Build backend only"
	@echo "  build-frontend        - Build frontend only"
	@echo "  docker-build          - Build Docker images"
	@echo "  docker-push           - Push Docker images to registry"
	@echo "  docker-up             - Start Docker Compose stack"
	@echo "  docker-down           - Stop Docker Compose stack"
	@echo "  local-backend         - Run backend locally (dev mode)"
	@echo "  local-frontend        - Run frontend locally (dev mode)"
	@echo "  helm-lint             - Lint Helm chart"
	@echo "  helm-install          - Install Helm chart to Kubernetes"
	@echo "  helm-uninstall        - Uninstall Helm chart from Kubernetes"
	@echo "  test                  - Run tests"
	@echo "  clean                 - Clean up generated files"

build: build-backend build-frontend

build-backend:
	@echo "Building backend..."
	cd backend && pip install -e . --quiet
	@echo "✓ Backend ready"

build-frontend:
	@echo "Building frontend..."
	cd frontend && npm install --silent && npm run build --silent
	@echo "✓ Frontend ready"

docker-build:
	@echo "Building Docker images..."
	docker build -f docker/Dockerfile.backend -t taskflow-backend:latest .
	docker build -f docker/Dockerfile.frontend -t taskflow-frontend:latest .
	@echo "✓ Docker images built"

docker-push:
	@echo "Pushing Docker images to registry..."
	docker tag taskflow-backend:latest ghcr.io/$${GITHUB_REPOSITORY_OWNER}/taskflow-backend:latest
	docker tag taskflow-frontend:latest ghcr.io/$${GITHUB_REPOSITORY_OWNER}/taskflow-frontend:latest
	docker push ghcr.io/$${GITHUB_REPOSITORY_OWNER}/taskflow-backend:latest
	docker push ghcr.io/$${GITHUB_REPOSITORY_OWNER}/taskflow-frontend:latest
	@echo "✓ Images pushed"

docker-up:
	@echo "Starting Docker Compose stack..."
	docker-compose up -d
	@echo "✓ Stack started"
	@echo ""
	@echo "Services available:"
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs:    http://localhost:8000/docs"
	@echo "  Grafana:     http://localhost:3001 (admin/admin)"
	@echo "  Prometheus:  http://localhost:9090"
	@echo ""
	@echo "Demo credentials:"
	@echo "  alice@example.com / password123"

docker-down:
	@echo "Stopping Docker Compose stack..."
	docker-compose down -v
	@echo "✓ Stack stopped"

local-backend:
	@echo "Starting backend locally..."
	cd backend && \
	export DATABASE_URL="postgresql://taskflow:taskflow@localhost/taskflow" && \
	export REDIS_URL="redis://localhost:6379/0" && \
	export JWT_SECRET="dev-secret" && \
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

local-frontend:
	@echo "Starting frontend locally..."
	cd frontend && npm run dev

helm-lint:
	@echo "Linting Helm chart..."
	helm lint helm/
	helm template taskflow helm/ > /dev/null
	@echo "✓ Chart valid"

helm-install:
	@echo "Installing Helm chart..."
	helm install taskflow helm/ \
		-f helm/values.yaml \
		-f helm/values-dev.yaml \
		--namespace taskflow \
		--create-namespace
	@echo "✓ Chart installed"
	@echo ""
	@echo "Check status:"
	@echo "  kubectl get pods -n taskflow"
	@echo "  kubectl get svc -n taskflow"

helm-uninstall:
	@echo "Uninstalling Helm chart..."
	helm uninstall taskflow --namespace taskflow
	kubectl delete namespace taskflow --ignore-not-found
	@echo "✓ Chart uninstalled"

test:
	@echo "Running tests..."
	cd backend && python -m pytest tests/ -v --cov=app
	@echo "✓ Tests passed"

clean:
	@echo "Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .next -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name node_modules -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleanup complete"
