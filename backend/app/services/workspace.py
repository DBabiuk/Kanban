import re
import uuid
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workspace import WorkspaceRole, ROLE_LEVEL
from app.repositories.user import UserRepository
from app.repositories.workspace import WorkspaceRepository
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceOut,
    WorkspaceDetailOut,
    MemberOut,
    InviteMemberRequest,
    UpdateMemberRoleRequest,
)
from app.schemas.user import UserOut


def _slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug[:120] or "workspace"


def _to_workspace_out(workspace, role: WorkspaceRole) -> WorkspaceOut:
    return WorkspaceOut(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        owner_id=workspace.owner_id,
        created_at=workspace.created_at,
        my_role=role,
    )


def _to_workspace_detail(workspace, role: WorkspaceRole) -> WorkspaceDetailOut:
    members_out = [
        MemberOut(
            user=UserOut.model_validate(m.user),
            role=m.role,
            joined_at=m.joined_at,
        )
        for m in workspace.members
    ]
    return WorkspaceDetailOut(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        owner_id=workspace.owner_id,
        created_at=workspace.created_at,
        my_role=role,
        members=members_out,
    )


class WorkspaceService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = WorkspaceRepository(session)
        self.user_repo = UserRepository(session)

    async def list_workspaces(self, user_id: uuid.UUID) -> list[WorkspaceOut]:
        rows = await self.repo.list_for_user(user_id)
        return [_to_workspace_out(ws, role) for ws, role in rows]

    async def create_workspace(
        self, data: WorkspaceCreate, owner_id: uuid.UUID
    ) -> WorkspaceDetailOut:
        slug = _slugify(data.name)
        workspace = await self.repo.create(name=data.name, slug=slug, owner_id=owner_id)
        await self.repo.add_member(workspace.id, owner_id, WorkspaceRole.owner)

        # Reload with members
        workspace = await self.repo.get_by_id(workspace.id)
        return _to_workspace_detail(workspace, WorkspaceRole.owner)

    async def get_workspace(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID
    ) -> WorkspaceDetailOut:
        workspace = await self.repo.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

        member = await self.repo.get_member(workspace_id, user_id)
        if not member:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member")

        return _to_workspace_detail(workspace, member.role)

    async def update_workspace(
        self, workspace_id: uuid.UUID, data: WorkspaceUpdate
    ) -> WorkspaceDetailOut:
        workspace = await self.repo.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

        updated = await self.repo.update(
            workspace,
            name=data.name,
            slug=_slugify(data.name),
        )
        # Determine owner role for response (owner called this endpoint)
        member = next(m for m in updated.members if m.user_id == updated.owner_id)
        return _to_workspace_detail(updated, member.role)

    async def delete_workspace(self, workspace_id: uuid.UUID) -> None:
        workspace = await self.repo.get_by_id_simple(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        await self.repo.delete(workspace)

    async def invite_member(
        self, workspace_id: uuid.UUID, data: InviteMemberRequest, inviter_role: WorkspaceRole
    ) -> MemberOut:
        # Only owner can assign owner role
        if data.role == WorkspaceRole.owner and inviter_role != WorkspaceRole.owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only owner can assign owner role",
            )

        target_user = await self.user_repo.get_by_email(data.email)
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User with this email not found",
            )

        existing = await self.repo.get_member(workspace_id, target_user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User is already a member",
            )

        member = await self.repo.add_member(workspace_id, target_user.id, data.role)
        # Reload with user
        member = await self.repo.get_member(workspace_id, target_user.id)
        return MemberOut(
            user=UserOut.model_validate(member.user),
            role=member.role,
            joined_at=member.joined_at,
        )

    async def update_member_role(
        self,
        workspace_id: uuid.UUID,
        target_user_id: uuid.UUID,
        data: UpdateMemberRoleRequest,
        owner_id: uuid.UUID,
    ) -> MemberOut:
        if target_user_id == owner_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change your own role",
            )

        member = await self.repo.get_member(workspace_id, target_user_id)
        if not member:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

        updated = await self.repo.update_member_role(member, data.role)
        return MemberOut(
            user=UserOut.model_validate(updated.user),
            role=updated.role,
            joined_at=updated.joined_at,
        )

    async def remove_member(
        self,
        workspace_id: uuid.UUID,
        target_user_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_role: WorkspaceRole,
    ) -> None:
        workspace = await self.repo.get_by_id_simple(workspace_id)
        if workspace and workspace.owner_id == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the workspace owner",
            )

        # Members can remove themselves; owners can remove anyone
        if target_user_id != current_user_id and current_role != WorkspaceRole.owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only owner can remove other members",
            )

        member = await self.repo.get_member(workspace_id, target_user_id)
        if not member:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

        await self.repo.remove_member(member)
