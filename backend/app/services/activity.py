import uuid

from redis.asyncio import Redis

from app.core.events import publish_board_event
from app.db.session import AsyncSessionLocal
from app.repositories.activity import ActivityRepository
from app.schemas.activity import ActivityOut


async def log_and_broadcast(
    redis: Redis,
    board_id: uuid.UUID,
    user_id: uuid.UUID | None,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    meta: dict,
) -> None:
    """Create an ActivityLog entry and broadcast it as a WebSocket event.

    Designed to run as a FastAPI ``BackgroundTask`` — opens its own DB session
    so it executes after the main request's transaction is already committed.
    Failures are silently swallowed (activity is best-effort).
    """
    try:
        async with AsyncSessionLocal() as db:
            entry = await ActivityRepository(db).create(
                board_id=board_id,
                user_id=user_id,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                meta=meta,
            )
            await db.commit()

        activity_out = ActivityOut.model_validate(entry)
        await publish_board_event(
            redis, board_id, "activity.created", activity_out.model_dump(mode="json"),
        )
    except Exception:
        pass  # activity log must never break the main flow
