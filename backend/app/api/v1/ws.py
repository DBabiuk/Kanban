import uuid
from collections import defaultdict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError

from app.core.security import decode_access_token
from app.db.session import AsyncSessionLocal
from app.db.redis import get_redis_pool
from app.repositories.board import BoardRepository
from app.repositories.user import UserRepository
from app.repositories.workspace import WorkspaceRepository

ws_router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """In-process WebSocket room manager.

    One room per board — identified by board_id string.
    Used by the Redis subscriber to broadcast events to connected clients.
    """

    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, board_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._rooms[board_id].add(ws)

    def disconnect(self, board_id: str, ws: WebSocket) -> None:
        self._rooms[board_id].discard(ws)
        if not self._rooms[board_id]:
            self._rooms.pop(board_id, None)

    async def broadcast(self, board_id: str, message: str) -> None:
        """Send a raw JSON string to every client in the board room.

        Silently removes stale connections on send failure.
        """
        dead: set[WebSocket] = set()
        for ws in list(self._rooms.get(board_id, set())):
            try:
                await ws.send_text(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._rooms[board_id].discard(ws)


# Module-level singleton — shared between the WS endpoint and the subscriber task
manager = ConnectionManager()


async def start_redis_subscriber() -> None:
    """Long-running background task that bridges Redis pub/sub to WebSocket clients.

    Pattern-subscribes to ``board:*`` so it covers all active boards with a
    single connection.  Run this as an ``asyncio.Task`` inside the app lifespan.
    """
    from redis.asyncio import Redis

    redis = Redis(connection_pool=get_redis_pool())
    pubsub = redis.pubsub()
    await pubsub.psubscribe("board:*")

    try:
        async for message in pubsub.listen():
            if message["type"] != "pmessage":
                continue
            channel: str = message["channel"]          # e.g. "board:<uuid>"
            board_id = channel.removeprefix("board:")
            data: str = message["data"]
            await manager.broadcast(board_id, data)
    finally:
        await pubsub.punsubscribe("board:*")
        await redis.aclose()


@ws_router.websocket("/ws/boards/{board_id}")
async def board_websocket(
    board_id: uuid.UUID,
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token"),
) -> None:
    """Real-time WebSocket channel for a single board.

    **Authentication:** pass the JWT access token as the ``?token=`` query
    parameter — browsers cannot set custom headers during the WS handshake.

    **Close codes:**
    - 4001 — authentication failed / token invalid / user inactive
    - 4003 — user is not a member of the board's workspace
    - 4004 — board not found
    """
    # ── Authenticate ─────────────────────────────────────────────────────────
    try:
        user_id_str = decode_access_token(token)
        user_id = uuid.UUID(user_id_str)
    except (JWTError, ValueError):
        await websocket.close(code=4001)
        return

    # ── Authorise ────────────────────────────────────────────────────────────
    async with AsyncSessionLocal() as db:
        user = await UserRepository(db).get_by_id(user_id)
        if not user or not user.is_active:
            await websocket.close(code=4001)
            return

        board = await BoardRepository(db).get_lean(board_id)
        if not board:
            await websocket.close(code=4004)
            return

        member = await WorkspaceRepository(db).get_member(board.workspace_id, user_id)
        if not member:
            await websocket.close(code=4003)
            return

    # ── Accept & run ─────────────────────────────────────────────────────────
    board_id_str = str(board_id)
    await manager.connect(board_id_str, websocket)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(board_id_str, websocket)
