import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import ActivityLog


class ActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        board_id: uuid.UUID,
        user_id: uuid.UUID | None,
        entity_type: str,
        entity_id: uuid.UUID,
        action: str,
        meta: dict,
    ) -> ActivityLog:
        entry = ActivityLog(
            board_id=board_id,
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            meta=meta,
        )
        self.session.add(entry)
        await self.session.flush()
        # actor is lazy="joined" — refresh so it's populated in the same session
        await self.session.refresh(entry, ["actor"])
        return entry

    async def list_for_board(
        self,
        board_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ActivityLog]:
        result = await self.session.execute(
            select(ActivityLog)
            .where(ActivityLog.board_id == board_id)
            .order_by(ActivityLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
