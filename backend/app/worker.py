import asyncio
import json
import logging
import time
from datetime import datetime, timedelta, timezone

from redis import asyncio as aioredis
from prometheus_client import start_http_server
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .db import async_session, init_db
from .metrics import job_duration_seconds, job_runs_total, queue_depth
from .models import Task, TaskStatus

logger = logging.getLogger(__name__)


async def process_task_event(db: AsyncSession, event: dict):
    task_id = event.get("task_id")
    action = event.get("action")

    task = await db.get(Task, task_id)
    if not task:
        return

    if action == "mark_overdue":
        task.status = TaskStatus.IN_PROGRESS.value
        await db.commit()
        logger.info(f"Marked task {task_id} as overdue")


async def scan_overdue_tasks(db: AsyncSession):
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Task).where(
            and_(
                Task.due_date < now,
                Task.status.in_([TaskStatus.TODO.value, TaskStatus.IN_PROGRESS.value]),
            )
        )
    )
    tasks = result.scalars().all()

    for task in tasks:
        # In a real app, trigger a notification
        logger.info(f"Task {task.id} is overdue")

    return len(tasks)


async def aggregate_stats(db: AsyncSession):
    result = await db.execute(select(Task))
    all_tasks = result.scalars().all()
    logger.info(f"Stats: {len(all_tasks)} total tasks")
    return len(all_tasks)


async def run_worker():
    await init_db()
    redis = await aioredis.from_url(settings.redis_url)

    # Start metrics server on a different port
    start_http_server(9100)
    logger.info("Worker metrics server started on port 9100")

    while True:
        try:
            async with async_session() as db:
                # Scan overdue tasks
                start = time.time()
                overdue_count = await scan_overdue_tasks(db)
                duration = time.time() - start
                job_duration_seconds.labels(job="scan_overdue").observe(duration)
                job_runs_total.labels(job="scan_overdue", result="success").inc()
                logger.info(f"Overdue scan: {overdue_count} tasks, {duration:.3f}s")

                # Aggregate stats
                start = time.time()
                total = await aggregate_stats(db)
                duration = time.time() - start
                job_duration_seconds.labels(job="aggregate_stats").observe(duration)
                job_runs_total.labels(job="aggregate_stats", result="success").inc()
                logger.info(f"Stats aggregation: {total} tasks, {duration:.3f}s")

                # Update queue depth
                queue_len = await redis.llen("taskflow:queue")
                queue_depth.set(queue_len)

                # Process events from queue
                while True:
                    event_data = await redis.lpop("taskflow:queue")
                    if not event_data:
                        break

                    try:
                        event = json.loads(event_data)
                        start = time.time()
                        await process_task_event(db, event)
                        duration = time.time() - start
                        job_duration_seconds.labels(job="process_event").observe(duration)
                        job_runs_total.labels(job="process_event", result="success").inc()
                    except Exception as e:
                        logger.error(f"Error processing event: {e}")
                        job_runs_total.labels(job="process_event", result="error").inc()

        except Exception as e:
            logger.error(f"Worker error: {e}")
            job_runs_total.labels(job="worker_cycle", result="error").inc()

        await asyncio.sleep(30)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker())
