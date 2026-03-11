import uuid
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.board import Board, Column
from app.models.card import Card, Label
from app.schemas.board import ColumnReorderItem


class BoardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, board_id: uuid.UUID) -> Board | None:
        """Full load: columns → cards (with labels, assignees, creator) + board labels."""
        result = await self.session.execute(
            select(Board)
            .where(Board.id == board_id, Board.is_archived == False)
            .options(
                selectinload(Board.labels),
                selectinload(Board.columns).selectinload(Column.cards).selectinload(Card.labels),
                selectinload(Board.columns).selectinload(Column.cards).selectinload(Card.assignees),
                selectinload(Board.columns).selectinload(Column.cards).selectinload(Card.creator),
            )
        )
        return result.scalar_one_or_none()

    async def get_lean(self, board_id: uuid.UUID) -> Board | None:
        """Lightweight load for permission checks — no relationships."""
        result = await self.session.execute(
            select(Board).where(Board.id == board_id)
        )
        return result.scalar_one_or_none()

    async def list_for_workspace(self, workspace_id: uuid.UUID) -> list[Board]:
        result = await self.session.execute(
            select(Board)
            .where(Board.workspace_id == workspace_id, Board.is_archived == False)
            .order_by(Board.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(
        self, workspace_id: uuid.UUID, title: str, description: str | None
    ) -> Board:
        board = Board(workspace_id=workspace_id, title=title, description=description)
        self.session.add(board)
        await self.session.flush()
        await self.session.refresh(board, ["columns", "labels"])
        return board

    async def update(self, board: Board, **kwargs) -> Board:
        for key, value in kwargs.items():
            setattr(board, key, value)
        await self.session.flush()
        return board

    async def delete(self, board: Board) -> None:
        await self.session.delete(board)
        await self.session.flush()


class ColumnRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, column_id: uuid.UUID) -> Column | None:
        result = await self.session.execute(
            select(Column).where(Column.id == column_id)
        )
        return result.scalar_one_or_none()

    async def next_order(self, board_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(Column.order), -1)).where(
                Column.board_id == board_id
            )
        )
        return result.scalar_one() + 1

    async def create(
        self, board_id: uuid.UUID, title: str, color: str | None
    ) -> Column:
        order = await self.next_order(board_id)
        column = Column(board_id=board_id, title=title, color=color, order=order)
        self.session.add(column)
        await self.session.flush()
        await self.session.refresh(column)
        return column

    async def update(self, column: Column, **kwargs) -> Column:
        for key, value in kwargs.items():
            setattr(column, key, value)
        await self.session.flush()
        await self.session.refresh(column)
        return column

    async def delete(self, column: Column) -> None:
        await self.session.delete(column)
        await self.session.flush()

    async def reorder(self, board_id: uuid.UUID, items: list[ColumnReorderItem]) -> None:
        for item in items:
            await self.session.execute(
                update(Column)
                .where(Column.id == item.id, Column.board_id == board_id)
                .values(order=item.order)
            )
        await self.session.flush()
