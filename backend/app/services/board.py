import uuid
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.board import BoardRepository, ColumnRepository
from app.schemas.board import (
    BoardCreate, BoardUpdate, BoardDetailOut, BoardOut, ColumnOut,
    ColumnCreate, ColumnUpdate, ColumnsReorderRequest,
)


class BoardService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = BoardRepository(session)

    async def list_boards(self, workspace_id: uuid.UUID) -> list[BoardOut]:
        boards = await self.repo.list_for_workspace(workspace_id)
        return [BoardOut.model_validate(b) for b in boards]

    async def create_board(self, workspace_id: uuid.UUID, data: BoardCreate) -> BoardDetailOut:
        board = await self.repo.create(workspace_id, data.title, data.description)
        return BoardDetailOut.model_validate(board)

    async def get_board(self, board_id: uuid.UUID) -> BoardDetailOut:
        board = await self.repo.get_by_id(board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")
        return BoardDetailOut.model_validate(board)

    async def update_board(self, board_id: uuid.UUID, data: BoardUpdate) -> BoardDetailOut:
        board = await self.repo.get_by_id(board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")

        updates = data.model_dump(exclude_unset=True)
        updated = await self.repo.update(board, **updates)
        return BoardDetailOut.model_validate(updated)

    async def delete_board(self, board_id: uuid.UUID) -> None:
        board = await self.repo.get_by_id(board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")
        await self.repo.delete(board)


class ColumnService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = ColumnRepository(session)
        self.board_repo = BoardRepository(session)

    async def create_column(self, board_id: uuid.UUID, data: ColumnCreate) -> ColumnOut:
        column = await self.repo.create(board_id, data.title, data.color)
        return ColumnOut.model_validate(column)

    async def update_column(
        self, column_id: uuid.UUID, board_id: uuid.UUID, data: ColumnUpdate
    ) -> ColumnOut:
        column = await self.repo.get_by_id(column_id)
        if not column or column.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Column not found")

        updates = data.model_dump(exclude_unset=True)
        updated = await self.repo.update(column, **updates)
        return ColumnOut.model_validate(updated)

    async def delete_column(self, column_id: uuid.UUID, board_id: uuid.UUID) -> None:
        column = await self.repo.get_by_id(column_id)
        if not column or column.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Column not found")
        await self.repo.delete(column)

    async def reorder_columns(
        self, board_id: uuid.UUID, data: ColumnsReorderRequest
    ) -> list[ColumnOut]:
        await self.repo.reorder(board_id, data.columns)
        board = await self.board_repo.get_by_id(board_id)
        return [ColumnOut.model_validate(c) for c in sorted(board.columns, key=lambda c: c.order)]
