import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.events import publish_board_event
from app.core.permissions import (
    require_board_access, BoardAccess,
    require_card_access, CardAccess,
    require_column_access, ColumnAccess,
)
from app.db.redis import get_redis
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.schemas.card import CardCreate, CardOut, CardUpdate, LabelCreate, LabelOut
from app.services.activity import log_and_broadcast
from app.services.card import CardService, LabelService

cards_router = APIRouter(prefix="/columns", tags=["cards"])
card_router = APIRouter(prefix="/cards", tags=["cards"])
labels_router = APIRouter(prefix="/boards", tags=["labels"])
label_router = APIRouter(prefix="/labels", tags=["labels"])


# ── Cards (column-scoped) ──────────────────────────────────────────────────

@cards_router.post(
    "/{column_id}/cards",
    response_model=CardOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_card(
    body: CardCreate,
    background_tasks: BackgroundTasks,
    access: ColumnAccess = Depends(require_column_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).create_card(
        column_id=access.column.id,
        board_id=access.column.board_id,
        data=body,
        created_by=current_user.id,
    )
    board_id = access.column.board_id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.created", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, "created", {"title": result.title},
    )
    return result


# ── Cards (card-scoped) ────────────────────────────────────────────────────

@card_router.get("/{card_id}", response_model=CardOut)
async def get_card(
    access: CardAccess = Depends(require_card_access(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    return await CardService(db).get_card(access.card.id)


@card_router.patch("/{card_id}", response_model=CardOut)
async def update_card(
    body: CardUpdate,
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).update_card(access.card.id, body, access.board.id)
    board_id = access.board.id

    # Determine whether this is a move or a regular update
    changes = body.model_dump(exclude_unset=True)
    if "column_id" in changes:
        action = "moved"
        meta = {"title": result.title}
    else:
        action = "updated"
        meta = {"title": result.title, "changes": {k: str(v) for k, v in changes.items()}}

    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, action, meta,
    )
    return result


@card_router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card(
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    board_id = access.board.id
    card_id = access.card.id
    card_title = access.card.title
    await CardService(db).delete_card(card_id, board_id)
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.deleted", {"id": str(card_id)},
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", card_id, "deleted", {"title": card_title},
    )


# ── Card labels ────────────────────────────────────────────────────────────

@card_router.post("/{card_id}/labels/{label_id}", response_model=CardOut)
async def attach_label(
    label_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).attach_label(access.card.id, label_id, access.board.id)
    board_id = access.board.id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, "label_added", {"card_title": result.title},
    )
    return result


@card_router.delete("/{card_id}/labels/{label_id}", response_model=CardOut)
async def detach_label(
    label_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).detach_label(access.card.id, label_id, access.board.id)
    board_id = access.board.id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, "label_removed", {"card_title": result.title},
    )
    return result


# ── Card assignees ─────────────────────────────────────────────────────────

@card_router.post("/{card_id}/assignees/{user_id}", response_model=CardOut)
async def assign_user(
    user_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).assign_user(
        access.card.id, user_id, access.board.id, access.board.workspace_id
    )
    board_id = access.board.id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, "assigned", {"card_title": result.title},
    )
    return result


@card_router.delete("/{card_id}/assignees/{user_id}", response_model=CardOut)
async def unassign_user(
    user_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    access: CardAccess = Depends(require_card_access(WorkspaceRole.member)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await CardService(db).unassign_user(access.card.id, user_id, access.board.id)
    board_id = access.board.id
    background_tasks.add_task(
        publish_board_event, redis, board_id, "card.updated", result.model_dump(mode="json"),
    )
    background_tasks.add_task(
        log_and_broadcast, redis, board_id, current_user.id,
        "card", result.id, "unassigned", {"card_title": result.title},
    )
    return result


# ── Labels (board-scoped) ──────────────────────────────────────────────────

@labels_router.get("/{board_id}/labels", response_model=list[LabelOut])
async def list_labels(
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    return await LabelService(db).list_labels(access.board.id)


@labels_router.post(
    "/{board_id}/labels",
    response_model=LabelOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_label(
    body: LabelCreate,
    background_tasks: BackgroundTasks,
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.member)),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    result = await LabelService(db).create_label(access.board.id, body)
    background_tasks.add_task(
        publish_board_event, redis, access.board.id,
        "label.created", result.model_dump(mode="json"),
    )
    return result


# ── Labels (standalone) ────────────────────────────────────────────────────

@label_router.delete("/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_label(
    label_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    from app.repositories.card import LabelRepository
    from app.repositories.board import BoardRepository
    from app.repositories.workspace import WorkspaceRepository

    label = await LabelRepository(db).get_by_id(label_id)
    if not label:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Label not found")

    board = await BoardRepository(db).get_lean(label.board_id)
    member = await WorkspaceRepository(db).get_member(board.workspace_id, current_user.id)
    if not member:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not a workspace member")

    board_id = label.board_id
    await LabelService(db).delete_label(label_id, board_id)
    background_tasks.add_task(
        publish_board_event, redis, board_id,
        "label.deleted", {"id": str(label_id)},
    )
