# Publishing Docker Images to GitHub Container Registry

## Overview

This guide explains how to push TaskFlow Docker images to GitHub Container Registry (ghcr.io).

## Prerequisites

1. GitHub account with push access to the repository
2. GitHub Personal Access Token (PAT) with `write:packages` permission
3. Docker installed locally
4. Repository cloned and changes committed

## Option 1: Automatic via GitHub Actions (Recommended)

Images automatically build and push to ghcr.io when you push to `main` or `master` branch.

### Setup (One-time)

1. **Create GitHub Personal Access Token**
   - Go to: https://github.com/settings/tokens/new
   - Select scopes: `write:packages`, `read:packages`, `delete:packages`
   - Save the token (you'll need it once)

2. **No additional setup needed** - GitHub Actions has built-in GITHUB_TOKEN

3. **Just push to trigger**:
   ```bash
   git push origin main
   ```

Images will be available at:
- `ghcr.io/<username>/taskflow-backend:latest`
- `ghcr.io/<username>/taskflow-frontend:latest`
- `ghcr.io/<username>/taskflow-backend:main-<commit-sha>`
- `ghcr.io/<username>/taskflow-frontend:main-<commit-sha>`

## Option 2: Manual Push from Local Machine

### Setup (One-time)

1. **Create GitHub Personal Access Token**
   - Go to: https://github.com/settings/tokens/new
   - Scopes needed:
     - `write:packages` - push packages
     - `read:packages` - pull packages
     - `delete:packages` - delete packages
   - Copy the token

2. **Login to GitHub Container Registry**
   ```bash
   export CR_PAT=<your-token>
   echo $CR_PAT | docker login ghcr.io -u <your-username> --password-stdin
   ```

   Or interactively:
   ```bash
   docker login ghcr.io
   # Username: <your-username>
   # Password: <paste-your-token>
   ```

### Build Images

```bash
# Navigate to repo
cd /Users/mdraju/labs/todo-app

# Build backend
docker build -f docker/Dockerfile.backend \
  -t ghcr.io/<username>/taskflow-backend:latest \
  -t ghcr.io/<username>/taskflow-backend:$(git rev-parse --short HEAD) \
  .

# Build frontend
docker build -f docker/Dockerfile.frontend \
  -t ghcr.io/<username>/taskflow-frontend:latest \
  -t ghcr.io/<username>/taskflow-frontend:$(git rev-parse --short HEAD) \
  .
```

### Push Images

```bash
# Push backend
docker push ghcr.io/<username>/taskflow-backend:latest
docker push ghcr.io/<username>/taskflow-backend:$(git rev-parse --short HEAD)

# Push frontend
docker push ghcr.io/<username>/taskflow-frontend:latest
docker push ghcr.io/<username>/taskflow-frontend:$(git rev-parse --short HEAD)
```

### Verify Push

```bash
# List your packages
curl -H "Authorization: token $CR_PAT" \
  https://api.github.com/user/packages?package_type=container
```

## Option 3: Using Makefile (Easiest)

```bash
# Set your GitHub username
export GITHUB_REPOSITORY_OWNER=<your-username>

# Build and push
make docker-push
```

## Using Images in Kubernetes

After pushing, deploy with:

```bash
# Update values to point to your images
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-dev.yaml \
  --set backend.image.repository=ghcr.io/<username>/taskflow-backend \
  --set frontend.image.repository=ghcr.io/<username>/taskflow-frontend \
  -n taskflow
```

Or update helm/values.yaml:

```yaml
backend:
  image:
    repository: ghcr.io/<username>/taskflow-backend
    tag: latest

frontend:
  image:
    repository: ghcr.io/<username>/taskflow-frontend
    tag: latest
```

## Viewing Published Images

### Via GitHub UI

1. Go to your repository
2. Click "Packages" in the right sidebar
3. Find `taskflow-backend` and `taskflow-frontend`
4. Click to view versions and tags

### Via Docker CLI

```bash
# List images
docker images | grep taskflow

# Pull specific version
docker pull ghcr.io/<username>/taskflow-backend:latest
```

## Image Tags

Images are automatically tagged with:

| Tag | Description |
|-----|-------------|
| `latest` | Latest from main/master branch |
| `<branch>-<commit-sha>` | Branch and commit specific |
| `v1.0.0` | Semantic version (when releasing) |
| `main-abc1234` | Full branch reference |

## Troubleshooting

### "denied: installation resource forbidden"
```bash
# Verify authentication
docker logout
docker login ghcr.io
```

### "package already exists"
Add a unique tag:
```bash
docker tag taskflow-backend:latest \
  ghcr.io/<username>/taskflow-backend:$(date +%s)
docker push ghcr.io/<username>/taskflow-backend:$(date +%s)
```

### "unauthorized" or "failed to authorize"
Token may be expired or have insufficient permissions:
```bash
# Create new token with proper scopes:
# - write:packages
# - read:packages
# - delete:packages
```

## CI/CD Integration

The GitHub Actions workflow (`.github/workflows/build-push.yaml`) automatically:

1. Builds images on push to main/master
2. Runs Trivy security scanning
3. Pushes to ghcr.io
4. Lints Helm chart
5. Generates SBOM (Software Bill of Materials)

## Security Best Practices

1. **Keep token private** - Never commit tokens to git
2. **Use expiring tokens** - Set token expiration when creating
3. **Limit scopes** - Only grant needed permissions
4. **Scan images** - Trivy scans run automatically
5. **Use specific tags** - Avoid overwriting `latest`

## Image Sizes

Expected compressed sizes:
- Backend: ~200-300 MB
- Frontend: ~150-250 MB

## Next Steps

After pushing images:

1. ✅ Update Helm values to use your images
2. ✅ Deploy to Kubernetes: `helm install taskflow ./helm ...`
3. ✅ Monitor pull rates in GitHub Packages
4. ✅ Set up image retention policy if needed
5. ✅ Configure image signing for production

## Example: Complete Push Workflow

```bash
# 1. Make changes and commit
git add -A
git commit -m "feat: add new dashboard"

# 2. Build images locally (optional verification)
make docker-build

# 3. Push to GitHub (triggers GitHub Actions)
git push origin main

# 4. Wait for Actions to complete
# Monitor at: https://github.com/<username>/taskflow/actions

# 5. Deploy to Kubernetes
helm install taskflow ./helm \
  -f helm/values.yaml \
  -f helm/values-dev.yaml \
  -n taskflow
```

---

**Images ready to use in production Kubernetes deployments!**
