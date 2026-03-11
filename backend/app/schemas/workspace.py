import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.workspace import WorkspaceRole
from app.schemas.user import UserOut


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class WorkspaceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class MemberOut(BaseModel):
    user: UserOut
    role: WorkspaceRole
    joined_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    owner_id: uuid.UUID
    created_at: datetime
    my_role: WorkspaceRole  # injected by service

    model_config = {"from_attributes": True}


class WorkspaceDetailOut(WorkspaceOut):
    members: list[MemberOut]


class InviteMemberRequest(BaseModel):
    email: str
    role: WorkspaceRole = WorkspaceRole.member


class UpdateMemberRoleRequest(BaseModel):
    role: WorkspaceRole
