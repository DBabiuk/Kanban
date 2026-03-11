import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.user import User


class ActivityLog(Base):
    """Append-only log of board mutations.

    Records who did what to which entity.  Never updated — inserts only.
    ``user_id`` is SET NULL on user deletion so historical entries survive.
    ``entity_id`` carries no FK (the entity may be deleted).
    """
    __tablename__ = "activity_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("boards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    # 'card' | 'column'
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # UUID of the affected entity — no FK (entity may be deleted)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # 'created' | 'updated' | 'deleted' | 'moved' | 'label_added' |
    # 'label_removed' | 'assigned' | 'unassigned'
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    # Extra context displayed in the activity panel (card title, column name …)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )

    # Loaded eagerly when fetching the activity feed
    actor: Mapped[User | None] = relationship("User", foreign_keys=[user_id], lazy="joined")
