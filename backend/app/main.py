import time
import uuid
from contextlib import asynccontextmanager

from redis import asyncio as aioredis
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from prometheus_client import REGISTRY, CollectorRegistry, generate_latest, multiprocess
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import schemas
from .auth import create_access_token, get_current_user, hash_password, verify_password
from .config import settings
from .db import async_session, close_db, get_db, init_db
from .metrics import (
    app_info,
    cache_operations_duration_seconds,
    cache_requests_total,
    db_query_duration_seconds,
    http_request_duration_seconds,
    http_requests_total,
    job_duration_seconds,
    job_runs_total,
    queue_depth,
)
from .models import Comment, Project, Task, User, Workspace, WorkspaceMember, ActivityLog

redis_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client
    await init_db()
    redis_client = await aioredis.from_url(settings.redis_url)
    app_info.info({"version": settings.app_version, "environment": settings.environment})
    yield
    await close_db()
    if redis_client:
        await redis_client.close()


app = FastAPI(
    title="TaskFlow API",
    description="Production-style Kanban API for Kubernetes",
    version=settings.app_version,
    lifespan=lifespan,
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path in ["/metrics", "/healthz", "/readyz", "/livez"]:
        return await call_next(request)

    start_time = time.time()
    route = request.scope.get("route")
    path = route.path if route else request.url.path
    method = request.method

    response = await call_next(request)

    duration = time.time() - start_time
    status_code = response.status_code

    http_requests_total.labels(method=method, route=path, status=status_code).inc()
    http_request_duration_seconds.labels(method=method, route=path).observe(duration)

    return response


async def log_activity(
    db: AsyncSession,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: uuid.UUID | None = None,
    changes: dict | None = None,
):
    log = ActivityLog(
        workspace_id=workspace_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        changes=changes,
    )
    db.add(log)
    await db.flush()


@app.get("/metrics")
async def metrics():
    return generate_latest(REGISTRY)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/readyz")
async def readyz(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(select(1))
        if redis_client:
            await redis_client.ping()
        return {"status": "ready"}
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready"},
        )


@app.get("/livez")
async def livez():
    return {"status": "alive"}


@app.post("/api/auth/register", response_model=schemas.TokenResponse)
async def register(user_data: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    existing_user = await db.execute(select(User).where(User.email == user_data.email))
    if existing_user.scalar():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=user_data.email,
        name=user_data.name,
        hashed_password=hash_password(user_data.password),
    )
    db.add(user)
    await db.flush()

    workspace = Workspace(name=f"{user_data.name}'s Workspace", slug=f"workspace-{user.id}")
    db.add(workspace)
    await db.flush()

    member = WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role="admin")
    db.add(member)
    await db.commit()

    token = create_access_token(user.id)
    return {
        "access_token": token,
        "user": schemas.UserResponse.from_orm(user),
    }


@app.post("/api/auth/login", response_model=schemas.TokenResponse)
async def login(credentials: schemas.UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user.id)
    return {
        "access_token": token,
        "user": schemas.UserResponse.from_orm(user),
    }


@app.get("/api/users/me", response_model=schemas.UserResponse)
async def get_current_user_profile(
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/api/workspaces", response_model=list[schemas.WorkspaceResponse])
async def list_workspaces(
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Workspace).join(WorkspaceMember).where(WorkspaceMember.user_id == user_id)
    )
    return result.scalars().all()


@app.get("/api/projects", response_model=list[schemas.ProjectResponse])
async def list_projects(
    workspace_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    member = await db.execute(
        select(WorkspaceMember).where(
            (WorkspaceMember.workspace_id == workspace_id) & (WorkspaceMember.user_id == user_id)
        )
    )
    if not member.scalar():
        raise HTTPException(status_code=403, detail="Not a workspace member")

    result = await db.execute(
        select(Project).where(Project.workspace_id == workspace_id)
    )
    return result.scalars().all()


@app.post("/api/projects", response_model=schemas.ProjectResponse)
async def create_project(
    project_data: schemas.ProjectCreate,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    member = await db.execute(
        select(WorkspaceMember).where(
            (WorkspaceMember.workspace_id == workspace_id) & (WorkspaceMember.user_id == user_id)
        )
    )
    if not member.scalar():
        raise HTTPException(status_code=403, detail="Not a workspace member")

    project = Project(workspace_id=workspace_id, **project_data.dict())
    db.add(project)
    await db.flush()
    await log_activity(db, workspace_id, user_id, "create", "project", project.id)
    await db.commit()
    return project


@app.get("/api/projects/{project_id}", response_model=schemas.ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cache_key = f"project:{project_id}"
    if redis_client:
        cached = await redis_client.get(cache_key)
        if cached:
            cache_requests_total.labels(result="hit").inc()
            # In a real app, deserialize cached data
            # For now, we'll just fall through

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if redis_client:
        await redis_client.setex(cache_key, 300, str(project.id))

    return project


@app.delete("/api/projects/{project_id}")
async def delete_project(
    project_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    member = await db.execute(
        select(WorkspaceMember).where(
            (WorkspaceMember.workspace_id == project.workspace_id) & (WorkspaceMember.user_id == user_id)
        )
    )
    if not member.scalar():
        raise HTTPException(status_code=403, detail="Not a workspace member")

    tasks_result = await db.execute(select(Task).where(Task.project_id == project_id))
    for task in tasks_result.scalars().all():
        await db.delete(task)

    await log_activity(db, project.workspace_id, user_id, "delete", "project", project_id)
    if redis_client:
        await redis_client.delete(f"project:{project_id}", f"project:{project_id}:tasks")

    await db.delete(project)
    await db.commit()
    return {"deleted": True}


@app.get("/api/projects/{project_id}/tasks", response_model=list[schemas.TaskResponse])
async def list_project_tasks(
    project_id: uuid.UUID,
    status: str | None = None,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Task).where(Task.project_id == project_id)
    if status:
        query = query.where(Task.status == status)

    result = await db.execute(query)
    return result.scalars().all()


@app.post("/api/projects/{project_id}/tasks", response_model=schemas.TaskResponse)
async def create_task(
    project_id: uuid.UUID,
    task_data: schemas.TaskCreate,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    task = Task(project_id=project_id, created_by_id=user_id, **task_data.dict())
    db.add(task)
    await db.flush()
    await log_activity(db, project.workspace_id, user_id, "create", "task", task.id)
    if redis_client:
        await redis_client.delete(f"project:{project_id}:tasks")
    await db.commit()
    return task


@app.patch("/api/tasks/{task_id}", response_model=schemas.TaskResponse)
async def update_task(
    task_id: uuid.UUID,
    task_data: schemas.TaskUpdate,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_dict = task_data.dict(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(task, key, value)

    result = await db.execute(select(Project).where(Project.id == task.project_id))
    project = result.scalar()
    await log_activity(db, project.workspace_id, user_id, "update", "task", task.id, update_dict)
    if redis_client:
        await redis_client.delete(f"project:{task.project_id}:tasks")
    await db.commit()
    return task


@app.delete("/api/tasks/{task_id}")
async def delete_task(
    task_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    result = await db.execute(select(Project).where(Project.id == task.project_id))
    project = result.scalar()
    await log_activity(db, project.workspace_id, user_id, "delete", "task", task_id)
    if redis_client:
        await redis_client.delete(f"project:{task.project_id}:tasks")

    await db.delete(task)
    await db.commit()
    return {"deleted": True}


@app.post("/api/tasks/{task_id}/comments", response_model=schemas.CommentResponse)
async def create_comment(
    task_id: uuid.UUID,
    comment_data: schemas.CommentCreate,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    comment = Comment(task_id=task_id, author_id=user_id, **comment_data.dict())
    db.add(comment)
    await db.flush()

    result = await db.execute(select(Project).where(Project.id == task.project_id))
    project = result.scalar()
    await log_activity(db, project.workspace_id, user_id, "create", "comment", comment.id)
    await db.commit()
    return comment


@app.get("/api/projects/{project_id}/activity", response_model=list[schemas.ActivityLogResponse])
async def get_project_activity(
    project_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    result = await db.execute(
        select(ActivityLog).where(ActivityLog.workspace_id == project.workspace_id).order_by(ActivityLog.created_at.desc()).limit(100)
    )
    return result.scalars().all()


@app.get("/debug/slow")
async def debug_slow():
    if not settings.enable_debug_endpoints:
        raise HTTPException(status_code=404, detail="Not found")
    import asyncio
    await asyncio.sleep(5)
    return {"slow": True}


@app.get("/debug/error")
async def debug_error():
    if not settings.enable_debug_endpoints:
        raise HTTPException(status_code=404, detail="Not found")
    raise HTTPException(status_code=500, detail="Intentional error")
