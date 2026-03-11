import uuid
from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.card import CardOut, LabelOut


# ── Column ─────────────────────────────────────────────────────────────────

class ColumnOut(BaseModel):
    id: uuid.UUID
    board_id: uuid.UUID
    title: str
    color: str | None
    order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ColumnWithCardsOut(ColumnOut):
    cards: list[CardOut]


class ColumnCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    color: str | None = None


class ColumnUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=100)
    color: str | None = None


class ColumnReorderItem(BaseModel):
    id: uuid.UUID
    order: int


class ColumnsReorderRequest(BaseModel):
    columns: list[ColumnReorderItem]


# ── Board ──────────────────────────────────────────────────────────────────

class BoardOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    title: str
    description: str | None
    is_archived: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class BoardDetailOut(BoardOut):
    columns: list[ColumnWithCardsOut]
    labels: list[LabelOut]  # all labels defined on this board


class BoardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None


class BoardUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    is_archived: bool | None = None
