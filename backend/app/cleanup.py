import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from .db import async_session, init_db
from .models import ActivityLog

logger = logging.getLogger(__name__)


async def cleanup_old_data():
    await init_db()

    async with async_session() as db:
        # Delete activity logs older than 7 days
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=7)

        result = await db.execute(
            select(ActivityLog).where(ActivityLog.created_at < cutoff_date)
        )
        old_logs = result.scalars().all()
        count = len(old_logs)

        if count > 0:
            await db.execute(delete(ActivityLog).where(ActivityLog.created_at < cutoff_date))
            await db.commit()
            logger.info(f"Deleted {count} old activity logs")
        else:
            logger.info("No old activity logs to delete")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(cleanup_old_data())
