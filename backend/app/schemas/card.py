import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.card import Priority
from app.schemas.user import UserOut


class LabelOut(BaseModel):
    id: uuid.UUID
    board_id: uuid.UUID
    name: str
    color: str
    created_at: datetime

    model_config = {"from_attributes": True}


class LabelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class CardOut(BaseModel):
    id: uuid.UUID
    column_id: uuid.UUID
    board_id: uuid.UUID
    title: str
    description: str | None
    priority: Priority
    deadline: datetime | None
    order: int
    created_by: uuid.UUID | None
    creator: UserOut | None
    labels: list[LabelOut]
    assignees: list[UserOut]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None
    priority: Priority = Priority.none
    deadline: datetime | None = None


class CardUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=500)
    description: str | None = None
    priority: Priority | None = None
    deadline: datetime | None = None
    column_id: uuid.UUID | None = None  # move card to another column


class CardPositionItem(BaseModel):
    """Represents a card's new position after a drag event."""
    id: uuid.UUID
    column_id: uuid.UUID
    order: int


class CardsReorderRequest(BaseModel):
    """Sent after any drag event. Contains new positions for all affected cards."""
    cards: list[CardPositionItem]
