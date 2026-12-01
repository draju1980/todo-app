# CI/CD Pipeline Guide

This project uses GitHub Actions for continuous integration and deployment. Here's what's configured:

## Workflows

### 1. **test.yaml** - Code Quality & Testing
**Triggers:** Push to main/master, Pull Requests

Runs:
- Backend tests with PostgreSQL
- Frontend tests and build
- CodeQL security analysis
- Code coverage reports

**Key Steps:**
- Python 3.13 environment with pytest
- Node.js 20 with npm
- Automatically uploads coverage to Codecov

### 2. **build-push.yaml** - Docker Build & Security Scanning
**Triggers:** Push to main/master, Pull Requests, Daily schedule (2 AM UTC)

Runs:
- **Build Stage:**
  - Builds Docker images for backend and frontend
  - Publishes to GitHub Container Registry (GHCR)
  - Uses GitHub Actions cache for faster builds
  - Generates SBOM (Software Bill of Materials)

- **Security Stage:**
  - Trivy vulnerability scanning
  - Uploads results to GitHub Security tab
  - Comments on PRs with scan results

- **Size Check:**
  - Backend image limit: 500MB
  - Frontend image limit: 400MB
  - Fails build if images exceed limits

- **Helm Validation:**
  - Lints Helm charts
  - Validates Kubernetes manifests

### 3. **security.yaml** - Supply Chain Security
**Triggers:** Push (docker changes), Pull Requests, Daily schedule (1 AM UTC)

Runs:
- **SBOM Generation:** Creates Software Bill of Materials with Syft
- **Grype Scanning:** Vulnerability scanning for supply chain
- **Trivy FS Scan:** Filesystem security scan on source code
- **Dive Analysis:** Analyzes Docker image layers for optimization
- **License Check:** Scans for license compliance issues

Artifacts are stored for 30-90 days and available in Actions.

## Image Optimization Features

### Multi-stage Builds
- **Backend:** Separates build dependencies from runtime
  - Builder stage: Python build tools
  - Runtime stage: Minimal Python slim image with only runtime deps
  - Result: Smaller final image, better security

- **Frontend:** Optimized Next.js build
  - Dependencies stage: Installs production dependencies only
  - Builder stage: Builds Next.js app
  - Runtime stage: Alpine base with minimal footprint

### Security Hardening
- ✅ Non-root user (UID 10001)
- ✅ Read-only file systems where possible
- ✅ Minimal base images (python:3.13-slim, node:20-alpine)
- ✅ No unnecessary packages in runtime
- ✅ `.dockerignore` excludes dev files from context

### Size Optimization
- Multi-stage builds eliminate build tools from final image
- .dockerignore excludes unnecessary files
- npm cache cleaned after install
- Python uses --user flag to minimize install size
- Alpine Linux base for frontend

## Security Scanning

### Vulnerability Scanning
1. **Trivy** - Scans for CVEs in image layers
2. **Grype** - Additional vulnerability intelligence
3. **CodeQL** - Static analysis on source code
4. **Trivy FS** - Filesystem/dependency scanning

### Results Location
- **GitHub Security Tab:** Code scanning alerts, dependency scanning
- **SARIF Reports:** Detailed scan results
- **PR Comments:** Summary of findings on pull requests
- **Artifacts:** SBOM, detailed reports, analysis results

## Image Tags

Images are tagged as:
- `ghcr.io/<owner>/<repo>-<component>:latest` - Latest from main/master
- `ghcr.io/<owner>/<repo>-<component>:master-<sha>` - Git SHA tag
- `ghcr.io/<owner>/<repo>-<component>:<branch>` - Branch name
- `ghcr.io/<owner>/<repo>-<component>:v<version>` - Semantic version (if tagged)

## Registry Access

Images are published to GitHub Container Registry (GHCR):
- **Registry:** `ghcr.io`
- **Image:** `ghcr.io/<your-org>/<repo>-backend` and `ghcr.io/<your-org>/<repo>-frontend`
- **Authentication:** Uses `GITHUB_TOKEN` from Actions

## Running Workflows

### Automatically
- Workflows run on push to main/master
- Workflows run on pull requests
- Security scanning runs daily at scheduled times

### Manually
In GitHub UI:
1. Go to **Actions** tab
2. Select workflow
3. Click **Run workflow**

## Monitoring & Debugging

### View Workflow Logs
1. Go to **Actions** tab
2. Select workflow run
3. Click job name to expand logs

### Common Issues

**Build fails due to image size:**
- Check `Build results` for image size
- Review `.dockerignore` for unnecessary files
- Review Dockerfile for optimization opportunities

**Security scan not running:**
- Check workflow permissions (must have `security-events: write`)
- Verify image was successfully built
- Check that image can be pulled

**Helm lint fails:**
- Run locally: `helm lint helm/`
- Check `helm/values.yaml` for schema errors

## Best Practices

1. **Always test locally before pushing:**
   ```bash
   # Build backend
   docker build -f docker/Dockerfile.backend -t backend:test .
   
   # Build frontend
   docker build -f docker/Dockerfile.frontend -t frontend:test .
   ```

2. **Review security findings:**
   - Check GitHub Security tab regularly
   - Prioritize fixing CRITICAL vulnerabilities
   - Track LICENSE compliance issues

3. **Monitor image sizes:**
   - Review Dive analysis for unnecessary layers
   - Optimize .dockerignore for build context

4. **Keep dependencies updated:**
   - Regularly update base images
   - Update Python/Node.js packages
   - Review security advisories

## Configuration

### Environment Variables
Check `.github/workflows/*.yaml` for available env vars:
- `REGISTRY`: GitHub Container Registry
- `IMAGE_NAME`: Repository name used for image naming

### Secrets Required
- `GITHUB_TOKEN`: Automatically provided by GitHub Actions

### Size Limits
Configured in `build-push.yaml`:
- Backend: 500MB maximum
- Frontend: 400MB maximum

## Resources
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Trivy Scanner](https://aquasecurity.github.io/trivy/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [SBOM Standards](https://sbom.cyclonedx.org/)
