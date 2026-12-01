import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from .auth import hash_password
from .db import async_session, init_db
from .models import (
    Comment,
    Project,
    Task,
    TaskPriority,
    TaskStatus,
    User,
    Workspace,
    WorkspaceMember,
)

logger = logging.getLogger(__name__)


async def seed_data():
    await init_db()

    async with async_session() as db:
        # Check if data already exists
        existing = await db.execute(select(User).limit(1))
        if existing.scalar():
            logger.info("Database already seeded, skipping")
            return

        # Create users
        alice = User(
            email="alice@example.com",
            name="Alice Johnson",
            hashed_password=hash_password("password123"),
        )
        bob = User(
            email="bob@example.com",
            name="Bob Smith",
            hashed_password=hash_password("password123"),
        )
        charlie = User(
            email="charlie@example.com",
            name="Charlie Brown",
            hashed_password=hash_password("password123"),
        )

        db.add_all([alice, bob, charlie])
        await db.flush()

        # Create workspace
        workspace = Workspace(
            name="Acme Corp",
            slug="acme-corp",
        )
        db.add(workspace)
        await db.flush()

        # Add members
        for user in [alice, bob, charlie]:
            member = WorkspaceMember(
                workspace_id=workspace.id,
                user_id=user.id,
                role="member" if user != alice else "admin",
            )
            db.add(member)

        await db.flush()

        # Create projects
        project1 = Project(
            workspace_id=workspace.id,
            name="Website Redesign",
            description="Modernize the company website",
        )
        project2 = Project(
            workspace_id=workspace.id,
            name="Mobile App",
            description="Native iOS and Android application",
        )

        db.add_all([project1, project2])
        await db.flush()

        now = datetime.now(timezone.utc)

        # Create tasks for project1
        tasks = [
            Task(
                project_id=project1.id,
                title="Design UI mockups",
                description="Create Figma designs for the new homepage",
                status=TaskStatus.IN_PROGRESS.value,
                priority=TaskPriority.HIGH.value,
                created_by_id=alice.id,
                assigned_to_id=bob.id,
                due_date=now + timedelta(days=7),
            ),
            Task(
                project_id=project1.id,
                title="Set up development environment",
                description="Configure Next.js and Tailwind",
                status=TaskStatus.DONE.value,
                priority=TaskPriority.MEDIUM.value,
                created_by_id=alice.id,
                assigned_to_id=charlie.id,
                due_date=now - timedelta(days=1),
            ),
            Task(
                project_id=project1.id,
                title="Implement responsive navigation",
                description="Mobile and desktop nav components",
                status=TaskStatus.TODO.value,
                priority=TaskPriority.HIGH.value,
                created_by_id=bob.id,
                assigned_to_id=alice.id,
                due_date=now + timedelta(days=5),
            ),
            Task(
                project_id=project1.id,
                title="Create footer component",
                description="Reusable footer with links",
                status=TaskStatus.TODO.value,
                priority=TaskPriority.LOW.value,
                created_by_id=charlie.id,
            ),
        ]

        # Create tasks for project2
        for i in range(5):
            task = Task(
                project_id=project2.id,
                title=f"Mobile feature {i+1}",
                description=f"Implement feature {i+1}",
                status=[TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE][i % 3],
                priority=[TaskPriority.HIGH, TaskPriority.MEDIUM, TaskPriority.LOW][i % 3],
                created_by_id=alice.id,
                assigned_to_id=[bob, charlie, alice][i % 3].id,
                due_date=now + timedelta(days=10 + i),
            )
            tasks.append(task)

        db.add_all(tasks)
        await db.flush()

        # Add some comments
        if tasks:
            comment = Comment(
                task_id=tasks[0].id,
                author_id=alice.id,
                content="Let's discuss the design approach in the next standup.",
            )
            db.add(comment)

        await db.commit()
        logger.info("Database seeded successfully")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed_data())
