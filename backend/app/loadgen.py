import asyncio
import logging
import math
import random
import time
from typing import Optional

from redis import asyncio as aioredis
import httpx
from prometheus_client import Counter, Histogram, start_http_server

logger = logging.getLogger(__name__)

# Loadgen metrics
loadgen_requests_total = Counter(
    "loadgen_requests_total",
    "Total requests sent",
    ["endpoint", "status"],
)

loadgen_request_duration_seconds = Histogram(
    "loadgen_request_duration_seconds",
    "Request latency",
    ["endpoint"],
)


class TaskFlowLoadGen:
    def __init__(self, backend_url: str, rps: int = 10, error_rate: float = 0.05):
        self.backend_url = backend_url.rstrip("/")
        self.target_rps = rps
        self.error_rate = error_rate
        self.client = None
        self.users = {}
        self.projects = {}

    async def setup(self):
        self.client = httpx.AsyncClient(timeout=10, verify=False)
        # Start metrics server on port 9101
        start_http_server(9101)
        logger.info("Loadgen metrics server started on port 9101")

    async def cleanup(self):
        if self.client:
            await self.client.aclose()

    async def register_user(self, email: str, name: str) -> Optional[dict]:
        try:
            response = await self.client.post(
                f"{self.backend_url}/api/auth/register",
                json={
                    "email": email,
                    "name": name,
                    "password": "loadgen123",
                },
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "id": data["user"]["id"],
                    "token": data["access_token"],
                    "email": email,
                }
            else:
                # Already registered
                return None
        except Exception as e:
            logger.error(f"Register failed: {e}")
            return None

    async def login_user(self, email: str) -> Optional[dict]:
        try:
            response = await self.client.post(
                f"{self.backend_url}/api/auth/login",
                json={"email": email, "password": "loadgen123"},
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "id": data["user"]["id"],
                    "token": data["access_token"],
                    "email": email,
                }
            return None
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return None

    async def ensure_user(self, email: str, name: str) -> Optional[dict]:
        if email in self.users:
            return self.users[email]

        user = await self.login_user(email)
        if not user:
            user = await self.register_user(email, name)

        if user:
            self.users[email] = user
        return user

    async def get_workspaces(self, user: dict) -> list:
        try:
            response = await self.client.get(
                f"{self.backend_url}/api/workspaces",
                headers={"Authorization": f"Bearer {user['token']}"},
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            logger.error(f"Get workspaces failed: {e}")
            return []

    async def list_projects(self, user: dict, workspace_id: str) -> list:
        try:
            response = await self.client.get(
                f"{self.backend_url}/api/projects?workspace_id={workspace_id}",
                headers={"Authorization": f"Bearer {user['token']}"},
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            logger.error(f"List projects failed: {e}")
            return []

    async def get_project_tasks(self, user: dict, project_id: str) -> list:
        endpoint = "get_project_tasks"
        start = time.time()
        try:
            response = await self.client.get(
                f"{self.backend_url}/api/projects/{project_id}/tasks",
                headers={"Authorization": f"Bearer {user['token']}"},
            )
            duration = time.time() - start
            status = response.status_code
            loadgen_requests_total.labels(endpoint=endpoint, status=status).inc()
            loadgen_request_duration_seconds.labels(endpoint=endpoint).observe(duration)
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            logger.error(f"Get tasks failed: {e}")
            loadgen_requests_total.labels(endpoint=endpoint, status="error").inc()
            return []

    async def create_task(self, user: dict, project_id: str) -> Optional[dict]:
        endpoint = "create_task"
        start = time.time()
        try:
            statuses = ["todo", "in_progress", "in_review", "done"]
            priorities = ["low", "medium", "high", "urgent"]
            response = await self.client.post(
                f"{self.backend_url}/api/projects/{project_id}/tasks",
                headers={"Authorization": f"Bearer {user['token']}"},
                json={
                    "title": f"Task {random.randint(1000, 9999)}",
                    "description": "Generated task",
                    "status": random.choice(statuses),
                    "priority": random.choice(priorities),
                },
            )
            duration = time.time() - start
            status = response.status_code
            loadgen_requests_total.labels(endpoint=endpoint, status=status).inc()
            loadgen_request_duration_seconds.labels(endpoint=endpoint).observe(duration)
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Create task failed: {e}")
            loadgen_requests_total.labels(endpoint=endpoint, status="error").inc()
            return None

    async def update_task(self, user: dict, task_id: str) -> bool:
        endpoint = "update_task"
        start = time.time()
        try:
            statuses = ["todo", "in_progress", "in_review", "done"]
            priorities = ["low", "medium", "high", "urgent"]
            response = await self.client.patch(
                f"{self.backend_url}/api/tasks/{task_id}",
                headers={"Authorization": f"Bearer {user['token']}"},
                json={
                    "status": random.choice(statuses),
                    "priority": random.choice(priorities),
                },
            )
            duration = time.time() - start
            status = response.status_code
            loadgen_requests_total.labels(endpoint=endpoint, status=status).inc()
            loadgen_request_duration_seconds.labels(endpoint=endpoint).observe(duration)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Update task failed: {e}")
            loadgen_requests_total.labels(endpoint=endpoint, status="error").inc()
            return False

    async def add_comment(self, user: dict, task_id: str) -> bool:
        endpoint = "add_comment"
        start = time.time()
        try:
            response = await self.client.post(
                f"{self.backend_url}/api/tasks/{task_id}/comments",
                headers={"Authorization": f"Bearer {user['token']}"},
                json={"content": f"Comment from loadgen at {time.time()}"},
            )
            duration = time.time() - start
            status = response.status_code
            loadgen_requests_total.labels(endpoint=endpoint, status=status).inc()
            loadgen_request_duration_seconds.labels(endpoint=endpoint).observe(duration)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Add comment failed: {e}")
            loadgen_requests_total.labels(endpoint=endpoint, status="error").inc()
            return False

    async def run_workload(self):
        # Ensure test users exist
        test_users = [
            ("loadgen1@example.com", "Loadgen User 1"),
            ("loadgen2@example.com", "Loadgen User 2"),
            ("loadgen3@example.com", "Loadgen User 3"),
        ]

        for email, name in test_users:
            user = await self.ensure_user(email, name)
            if user:
                workspaces = await self.get_workspaces(user)
                if workspaces:
                    workspace_id = workspaces[0]["id"]
                    projects = await self.list_projects(user, workspace_id)
                    if projects and len(projects) > 0:
                        project_id = projects[0]["id"]
                        self.projects[email] = (project_id, user)

        # Continuous load generation
        interval = 1.0 / max(self.target_rps, 1)
        last_time = time.time()

        while True:
            try:
                current_time = time.time()
                elapsed = current_time - last_time

                if elapsed >= interval:
                    last_time = current_time

                    # Pick random user and action
                    if self.users:
                        user_email = random.choice(list(self.users.keys()))
                        user = self.users[user_email]

                        # Weighted actions
                        action = random.choices(
                            ["get_tasks", "create_task", "update_task", "comment"],
                            weights=[40, 30, 20, 10],
                        )[0]

                        if user_email in self.projects:
                            project_id, _ = self.projects[user_email]

                            if action == "get_tasks":
                                await self.get_project_tasks(user, project_id)
                            elif action == "create_task":
                                await self.create_task(user, project_id)
                            elif action == "update_task":
                                tasks = await self.get_project_tasks(user, project_id)
                                if tasks:
                                    task = random.choice(tasks)
                                    await self.update_task(user, task["id"])
                            elif action == "comment":
                                tasks = await self.get_project_tasks(user, project_id)
                                if tasks:
                                    task = random.choice(tasks)
                                    await self.add_comment(user, task["id"])

                await asyncio.sleep(0.01)

            except Exception as e:
                logger.error(f"Workload error: {e}")
                await asyncio.sleep(1)


async def main():
    logging.basicConfig(level=logging.INFO)
    backend_url = "http://localhost:8000"
    rps = 20

    gen = TaskFlowLoadGen(backend_url, rps=rps)
    await gen.setup()

    try:
        await gen.run_workload()
    finally:
        await gen.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
