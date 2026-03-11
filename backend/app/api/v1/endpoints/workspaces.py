import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.permissions import require_workspace_role
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import WorkspaceMember, WorkspaceRole
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceDetailOut,
    WorkspaceOut,
    InviteMemberRequest,
    MemberOut,
    UpdateMemberRoleRequest,
    WorkspaceUpdate,
)
from app.services.workspace import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceOut])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).list_workspaces(current_user.id)


@router.post("", response_model=WorkspaceDetailOut, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    body: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).create_workspace(body, current_user.id)


@router.get("/{workspace_id}", response_model=WorkspaceDetailOut)
async def get_workspace(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).get_workspace(workspace_id, current_user.id)


@router.patch("/{workspace_id}", response_model=WorkspaceDetailOut)
async def update_workspace(
    workspace_id: uuid.UUID,
    body: WorkspaceUpdate,
    _: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.owner)),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).update_workspace(workspace_id, body)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: uuid.UUID,
    _: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.owner)),
    db: AsyncSession = Depends(get_db),
):
    await WorkspaceService(db).delete_workspace(workspace_id)


# ── Members ────────────────────────────────────────────────────────────────

@router.get("/{workspace_id}/members", response_model=list[MemberOut])
async def list_members(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    _: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    workspace = await WorkspaceService(db).get_workspace(workspace_id, current_user.id)
    return workspace.members


@router.post(
    "/{workspace_id}/members",
    response_model=MemberOut,
    status_code=status.HTTP_201_CREATED,
)
async def invite_member(
    workspace_id: uuid.UUID,
    body: InviteMemberRequest,
    member: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.owner)),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).invite_member(workspace_id, body, member.role)


@router.patch("/{workspace_id}/members/{target_user_id}", response_model=MemberOut)
async def update_member_role(
    workspace_id: uuid.UUID,
    target_user_id: uuid.UUID,
    body: UpdateMemberRoleRequest,
    member: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.owner)),
    db: AsyncSession = Depends(get_db),
):
    return await WorkspaceService(db).update_member_role(
        workspace_id, target_user_id, body, member.user_id
    )


@router.delete(
    "/{workspace_id}/members/{target_user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_member(
    workspace_id: uuid.UUID,
    target_user_id: uuid.UUID,
    member: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.viewer)),
    db: AsyncSession = Depends(get_db),
):
    await WorkspaceService(db).remove_member(
        workspace_id, target_user_id, member.user_id, member.role
    )
