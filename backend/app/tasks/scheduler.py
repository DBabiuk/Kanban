from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Module-level singleton — started/stopped in app lifespan
scheduler = AsyncIOScheduler(timezone="UTC")


def setup_scheduler() -> None:
    """Register recurring jobs.  Call once before ``scheduler.start()``."""
    from app.tasks.deadline_notifier import notify_upcoming_deadlines

    scheduler.add_job(
        notify_upcoming_deadlines,
        trigger=IntervalTrigger(hours=1),
        id="deadline_notifier",
        replace_existing=True,
        max_instances=1,   # never overlap; skip if previous run is still in progress
        coalesce=True,     # collapse missed fires into one when recovering from downtime
    )
