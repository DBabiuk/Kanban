import json
import uuid

from redis.asyncio import Redis


async def publish_board_event(
    redis: Redis,
    board_id: uuid.UUID,
    event_type: str,
    payload: dict,
) -> None:
    """Publish a real-time event to a board's Redis pub/sub channel.

    Uses best-effort delivery — callers should fire via BackgroundTasks
    so the DB transaction is committed before the event is dispatched.
    """
    channel = f"board:{board_id}"
    message = json.dumps({"type": event_type, "payload": payload})
    await redis.publish(channel, message)
