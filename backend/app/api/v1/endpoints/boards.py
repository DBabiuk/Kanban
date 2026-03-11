import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.events import publish_board_event
from app.core.permissions import (
    require_workspace_role, require_board_access, BoardAccess,
    require_column_access, ColumnAccess,
)
from app.db.redis import get_redis
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import WorkspaceMember, WorkspaceRole
from app.schemas.board import (
    BoardCreate, BoardDetailOut, BoardOut, BoardUpdate,
    ColumnCreate, ColumnOut, ColumnUpdate, ColumnsReorderRequest,
)
from app.schemas.card import CardsReorderRequest
from app.services.activity import log_and_broadcast
from app.services.board import BoardService, ColumnService
from app.services.card import CardService

boards_router = APIRouter(prefix="/workspaces/{workspace_id}/boards", tags=["boards"])
board_router = APIRouter(prefix="/boards", tags=["boards"])
column_router = APIRouter(prefix="/boards", tags=["columns"])
columns_router = APIRouter(prefix="/columns", tags=["columns"])


# ── Boards (workspace-scoped) ──────────────────────────────────────────────

@boards_router.get("", response_model=list[BoardOut])
async def list_boards(
    workspace_id: uuid.UUID,
    _: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    return await BoardService(db).list_boards(workspace_id)


@boards_router.post("", response_model=BoardDetailOut, status_code=status.HTTP_201_CREATED)
async def create_board(
    workspace_id: uuid.UUID,
    body: BoardCreate,
    _: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.member)),
    db: AsyncSession = Depends(get_db),
):
    return await BoardService(db).create_board(workspace_id, body)


# ── Boards (board-scoped) ──────────────────────────────────────────────────

@board_router.get("/{board_id}", response_model=BoardDetailOut)
async def get_board(
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    return await BoardService(db).get_board(access.board.id)


@board_router.patch("/{board_id}", response_model=BoardDetailOut)
async def update_board(
    body: BoardUpdate,
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.member)),
    db: AsyncSession = Depends(get_db),
):
    return await BoardService(db).update_board(access.board.id, body)


@board_router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.owner)),
    db: AsyncSession = Depends(get_db),
):
    await BoardService(db).delete_board(access.board.id)


@board_router.patch("/{board_id}/cards/reorder", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_cards(
    body: CardsReorderRequest,
    background_tasks: BackgroundTasks,
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.member)),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    await CardService(db).reorder_cards(access.board.id, body)
    payload = {"cards": [item.model_dump(mode="json") for item in body.cards]}
    background_tasks.add_task(
        publish_board_event, redis, access.board.id, "cards.reordered", payload,
    )


# ── Columns (board-scoped) ─────────────────────────────────────────────────

@column_router.post(
    "/{board_id}/columns",
    response_model=ColumnOut,
    status_code=status.HTTP_201_CREATED,
    tags=["columns"],
)
async def create_column(
    body: ColumnCreate,
    background_tasks: BackgroundTasks,
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await ColumnService(db).create_column(access.board.id, body)
    board_id = access.board.id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "column.created", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "column", result.id, "created", {"title": result.title},
    )
    return result


@column_router.patch(
    "/{board_id}/columns/reorder",
    response_model=list[ColumnOut],
    tags=["columns"],
)
async def reorder_columns(
    body: ColumnsReorderRequest,
    background_tasks: BackgroundTasks,
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.member)),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await ColumnService(db).reorder_columns(access.board.id, body)
    payload = {"columns": [col.model_dump(mode="json") for col in result]}
    background_tasks.add_task(
        publish_board_event, redis, access.board.id, "columns.reordered", payload,
    )
    return result


# ── Columns (standalone) ───────────────────────────────────────────────────

@columns_router.patch("/{column_id}", response_model=ColumnOut, tags=["columns"])
async def update_column(
    body: ColumnUpdate,
    background_tasks: BackgroundTasks,
    access: ColumnAccess = Depends(require_column_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await ColumnService(db).update_column(
        access.column.id, access.column.board_id, body
    )
    board_id = access.column.board_id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "column.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "column", result.id, "updated", {"title": result.title},
    )
    return result


@columns_router.delete("/{column_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["columns"])
async def delete_column(
    background_tasks: BackgroundTasks,
    access: ColumnAccess = Depends(require_column_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    board_id = access.column.board_id
    column_id = access.column.id
    column_title = access.column.title
    await ColumnService(db).delete_column(column_id, board_id)
    background_tasks.add_task(
        publish_board_event, redis, board_id, "column.deleted", {"id": str(column_id)},
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "column", column_id, "deleted", {"title": column_title},
    )
