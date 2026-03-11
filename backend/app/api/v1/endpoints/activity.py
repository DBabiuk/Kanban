from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_board_access, BoardAccess
from app.db.session import get_db
from app.models.workspace import WorkspaceRole
from app.repositories.activity import ActivityRepository
from app.schemas.activity import ActivityOut

activity_router = APIRouter(prefix="/boards", tags=["activity"])


@activity_router.get("/{board_id}/activity", response_model=list[ActivityOut])
async def get_board_activity(
    access: BoardAccess = Depends(require_board_access(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Return recent board activity in reverse-chronological order."""
    return await ActivityRepository(db).list_for_board(
        access.board.id, limit=limit, offset=offset,
    )
