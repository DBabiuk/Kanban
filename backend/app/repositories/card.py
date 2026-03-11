import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, update, func, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.card import Card, Label, CardLabel, CardAssignee


class CardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, card_id: uuid.UUID) -> Card | None:
        result = await self.session.execute(
            select(Card)
            .where(Card.id == card_id)
            .options(
                selectinload(Card.labels),
                selectinload(Card.assignees),
                selectinload(Card.creator),
            )
        )
        return result.scalar_one_or_none()

    async def get_lean(self, card_id: uuid.UUID) -> Card | None:
        result = await self.session.execute(select(Card).where(Card.id == card_id))
        return result.scalar_one_or_none()

    async def get_due_soon(self) -> list[Card]:
        """Cards with deadline in the next 24 h that haven't been notified recently.

        "Recently" = within the last 23 h, leaving a 1-hour overlap buffer so
        a card near the boundary is never silently skipped.
        """
        now = datetime.now(timezone.utc)
        window_end = now + timedelta(hours=24)
        no_repeat_before = now - timedelta(hours=23)

        result = await self.session.execute(
            select(Card)
            .where(
                Card.deadline.between(now, window_end),
                or_(
                    Card.last_notified_at.is_(None),
                    Card.last_notified_at < no_repeat_before,
                ),
            )
            .options(
                selectinload(Card.assignees),
                selectinload(Card.column),
            )
        )
        return list(result.scalars().all())

    async def next_order(self, column_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(Card.order), -1)).where(Card.column_id == column_id)
        )
        return result.scalar_one() + 1

    async def create(
        self,
        column_id: uuid.UUID,
        board_id: uuid.UUID,
        title: str,
        description: str | None,
        priority,
        deadline,
        created_by: uuid.UUID,
    ) -> Card:
        order = await self.next_order(column_id)
        card = Card(
            column_id=column_id,
            board_id=board_id,
            title=title,
            description=description,
            priority=priority,
            deadline=deadline,
            order=order,
            created_by=created_by,
        )
        self.session.add(card)
        await self.session.flush()
        return await self.get_by_id(card.id)

    async def update(self, card: Card, **kwargs) -> Card:
        for key, value in kwargs.items():
            setattr(card, key, value)
        await self.session.flush()
        return await self.get_by_id(card.id)

    async def delete(self, card: Card) -> None:
        await self.session.delete(card)
        await self.session.flush()

    async def reorder(self, column_id: uuid.UUID, items: list) -> None:
        for item in items:
            await self.session.execute(
                update(Card)
                .where(Card.id == item.id, Card.column_id == column_id)
                .values(order=item.order)
            )
        await self.session.flush()

    async def bulk_reorder(self, board_id: uuid.UUID, items: list) -> None:
        """Atomically update column_id + order for multiple cards.
        Validates each card belongs to the board before updating.
        """
        for item in items:
            await self.session.execute(
                update(Card)
                .where(Card.id == item.id, Card.board_id == board_id)
                .values(column_id=item.column_id, order=item.order)
            )
        await self.session.flush()

    # ── Labels ───────────────────────────────────────────────────────────────

    async def attach_label(self, card_id: uuid.UUID, label_id: uuid.UUID) -> None:
        existing = await self.session.execute(
            select(CardLabel).where(
                CardLabel.card_id == card_id, CardLabel.label_id == label_id
            )
        )
        if not existing.scalar_one_or_none():
            self.session.add(CardLabel(card_id=card_id, label_id=label_id))
            await self.session.flush()

    async def detach_label(self, card_id: uuid.UUID, label_id: uuid.UUID) -> None:
        await self.session.execute(
            delete(CardLabel).where(
                CardLabel.card_id == card_id, CardLabel.label_id == label_id
            )
        )
        await self.session.flush()

    # ── Assignees ─────────────────────────────────────────────────────────────

    async def assign_user(self, card_id: uuid.UUID, user_id: uuid.UUID) -> None:
        existing = await self.session.execute(
            select(CardAssignee).where(
                CardAssignee.card_id == card_id, CardAssignee.user_id == user_id
            )
        )
        if not existing.scalar_one_or_none():
            self.session.add(CardAssignee(card_id=card_id, user_id=user_id))
            await self.session.flush()

    async def unassign_user(self, card_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self.session.execute(
            delete(CardAssignee).where(
                CardAssignee.card_id == card_id, CardAssignee.user_id == user_id
            )
        )
        await self.session.flush()


class LabelRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, label_id: uuid.UUID) -> Label | None:
        result = await self.session.execute(select(Label).where(Label.id == label_id))
        return result.scalar_one_or_none()

    async def list_for_board(self, board_id: uuid.UUID) -> list[Label]:
        result = await self.session.execute(
            select(Label).where(Label.board_id == board_id).order_by(Label.created_at)
        )
        return list(result.scalars().all())

    async def create(self, board_id: uuid.UUID, name: str, color: str) -> Label:
        label = Label(board_id=board_id, name=name, color=color)
        self.session.add(label)
        await self.session.flush()
        await self.session.refresh(label)
        return label

    async def delete(self, label: Label) -> None:
        await self.session.delete(label)
        await self.session.flush()
