import uuid
from datetime import datetime
from pydantic import BaseModel
from app.schemas.user import UserOut


class ActivityOut(BaseModel):
    id: uuid.UUID
    board_id: uuid.UUID
    user_id: uuid.UUID | None
    entity_type: str
    entity_id: uuid.UUID
    action: str
    meta: dict
    created_at: datetime
    actor: UserOut | None

    model_config = {"from_attributes": True}
