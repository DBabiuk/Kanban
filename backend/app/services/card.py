import uuid
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.card import Priority
from app.repositories.board import BoardRepository
from app.repositories.card import CardRepository, LabelRepository
from app.repositories.workspace import WorkspaceRepository
from app.schemas.card import CardCreate, CardUpdate, CardOut, LabelCreate, LabelOut, CardsReorderRequest


class CardService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = CardRepository(session)
        self.board_repo = BoardRepository(session)

    async def create_card(
        self,
        column_id: uuid.UUID,
        board_id: uuid.UUID,
        data: CardCreate,
        created_by: uuid.UUID,
    ) -> CardOut:
        card = await self.repo.create(
            column_id=column_id,
            board_id=board_id,
            title=data.title,
            description=data.description,
            priority=data.priority,
            deadline=data.deadline,
            created_by=created_by,
        )
        return CardOut.model_validate(card)

    async def get_card(self, card_id: uuid.UUID) -> CardOut:
        card = await self.repo.get_by_id(card_id)
        if not card:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")
        return CardOut.model_validate(card)

    async def update_card(
        self, card_id: uuid.UUID, data: CardUpdate, board_id: uuid.UUID
    ) -> CardOut:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")

        updates = data.model_dump(exclude_unset=True)

        # Validate column move stays within same board
        if "column_id" in updates:
            from app.models.board import Column
            from sqlalchemy import select
            result = await self.session.execute(
                select(Column).where(
                    Column.id == updates["column_id"],
                    Column.board_id == board_id,
                )
            )
            if not result.scalar_one_or_none():
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    "Target column does not belong to this board",
                )
            # Place at end of target column
            from app.repositories.card import CardRepository as CR
            updates["order"] = await CR(self.session).next_order(updates["column_id"])

        updated = await self.repo.update(card, **updates)
        return CardOut.model_validate(updated)

    async def delete_card(self, card_id: uuid.UUID, board_id: uuid.UUID) -> None:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")
        await self.repo.delete(card)

    async def attach_label(
        self, card_id: uuid.UUID, label_id: uuid.UUID, board_id: uuid.UUID
    ) -> CardOut:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")

        label = await LabelRepository(self.session).get_by_id(label_id)
        if not label or label.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Label not found on this board")

        await self.repo.attach_label(card_id, label_id)
        return CardOut.model_validate(await self.repo.get_by_id(card_id))

    async def detach_label(
        self, card_id: uuid.UUID, label_id: uuid.UUID, board_id: uuid.UUID
    ) -> CardOut:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")
        await self.repo.detach_label(card_id, label_id)
        return CardOut.model_validate(await self.repo.get_by_id(card_id))

    async def assign_user(
        self,
        card_id: uuid.UUID,
        user_id: uuid.UUID,
        board_id: uuid.UUID,
        workspace_id: uuid.UUID,
    ) -> CardOut:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")

        # Ensure user is a workspace member
        member = await WorkspaceRepository(self.session).get_member(workspace_id, user_id)
        if not member:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "User is not a workspace member"
            )

        await self.repo.assign_user(card_id, user_id)
        return CardOut.model_validate(await self.repo.get_by_id(card_id))

    async def unassign_user(
        self, card_id: uuid.UUID, user_id: uuid.UUID, board_id: uuid.UUID
    ) -> CardOut:
        card = await self.repo.get_lean(card_id)
        if not card or card.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Card not found")
        await self.repo.unassign_user(card_id, user_id)
        return CardOut.model_validate(await self.repo.get_by_id(card_id))

    async def reorder_cards(
        self, board_id: uuid.UUID, data: CardsReorderRequest
    ) -> None:
        """Bulk update card positions after a drag event."""
        if not data.cards:
            return

        # Validate all target columns belong to this board
        col_ids = {item.column_id for item in data.cards}
        from app.models.board import Column
        from sqlalchemy import select
        result = await self.session.execute(
            select(Column.id).where(
                Column.id.in_(col_ids),
                Column.board_id == board_id,
            )
        )
        valid_col_ids = {row[0] for row in result.all()}
        if col_ids - valid_col_ids:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "One or more target columns do not belong to this board",
            )

        await self.repo.bulk_reorder(board_id, data.cards)


class LabelService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = LabelRepository(session)

    async def list_labels(self, board_id: uuid.UUID) -> list[LabelOut]:
        labels = await self.repo.list_for_board(board_id)
        return [LabelOut.model_validate(l) for l in labels]

    async def create_label(self, board_id: uuid.UUID, data: LabelCreate) -> LabelOut:
        label = await self.repo.create(board_id, data.name, data.color)
        return LabelOut.model_validate(label)

    async def delete_label(self, label_id: uuid.UUID, board_id: uuid.UUID) -> None:
        label = await self.repo.get_by_id(label_id)
        if not label or label.board_id != board_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Label not found")
        await self.repo.delete(label)
