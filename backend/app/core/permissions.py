import uuid
from dataclasses import dataclass
from fastapi import Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.board import Board, Column
from app.models.card import Card
from app.models.user import User
from app.models.workspace import WorkspaceMember, WorkspaceRole, ROLE_LEVEL
from app.repositories.board import BoardRepository, ColumnRepository
from app.repositories.card import CardRepository
from app.repositories.workspace import WorkspaceRepository


# ── Workspace-level RBAC ───────────────────────────────────────────────────

def require_workspace_role(min_role: WorkspaceRole):
    """Returns WorkspaceMember of the current user."""

    async def dependency(
        workspace_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> WorkspaceMember:
        member = await WorkspaceRepository(db).get_member(workspace_id, current_user.id)

        if not member:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You are not a member of this workspace")

        if ROLE_LEVEL[member.role] < ROLE_LEVEL[min_role]:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, f"Requires '{min_role.value}' role or higher"
            )

        return member

    return dependency


# ── Board-level RBAC ───────────────────────────────────────────────────────

@dataclass
class BoardAccess:
    board: Board
    member: WorkspaceMember


def require_board_access(min_role: WorkspaceRole):
    """
    Resolves board from path, checks workspace membership.
    Returns BoardAccess(board, member).
    """

    async def dependency(
        board_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> BoardAccess:
        board = await BoardRepository(db).get_by_id(board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")

        member = await WorkspaceRepository(db).get_member(board.workspace_id, current_user.id)
        if not member:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not a workspace member")

        if ROLE_LEVEL[member.role] < ROLE_LEVEL[min_role]:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, f"Requires '{min_role.value}' role or higher"
            )

        return BoardAccess(board=board, member=member)

    return dependency


# ── Column-level RBAC ──────────────────────────────────────────────────────

@dataclass
class ColumnAccess:
    column: Column
    board: Board
    member: WorkspaceMember


def require_column_access(min_role: WorkspaceRole):
    """Resolves column → board → workspace membership."""

    async def dependency(
        column_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> ColumnAccess:
        column = await ColumnRepository(db).get_by_id(column_id)
        if not column:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Column not found")

        board = await BoardRepository(db).get_by_id(column.board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")

        member = await WorkspaceRepository(db).get_member(board.workspace_id, current_user.id)
        if not member:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not a workspace member")

        if ROLE_LEVEL[member.role] < ROLE_LEVEL[min_role]:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, f"Requires '{min_role.value}' role or higher"
            )

        return ColumnAccess(column=column, board=board, member=member)

    return dependency


# ── Card-level RBAC ────────────────────────────────────────────────────────

@dataclass
class CardAccess:
    card: Card
    board: Board
    member: WorkspaceMember


def require_card_access(min_role: WorkspaceRole):
    """Resolves card → board → workspace membership."""

    async def dependency(
        card_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> CardAccess:
        card = await CardRepository(db).get_lean(card_id)
        if not card:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")

        board = await BoardRepository(db).get_lean(card.board_id)
        if not board:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Board not found")

        member = await WorkspaceRepository(db).get_member(board.workspace_id, current_user.id)
        if not member:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not a workspace member")

        if ROLE_LEVEL[member.role] < ROLE_LEVEL[min_role]:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, f"Requires '{min_role.value}' role or higher"
            )

        return CardAccess(card=card, board=board, member=member)

    return dependency
