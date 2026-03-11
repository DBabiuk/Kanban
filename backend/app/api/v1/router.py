from fastapi import APIRouter
from app.api.v1.endpoints import health, auth, workspaces
from app.api.v1.endpoints.boards import (
    boards_router, board_router, column_router, columns_router
)
from app.api.v1.endpoints.cards import (
    cards_router, card_router, labels_router, label_router
)
from app.api.v1.ws import ws_router
from app.api.v1.endpoints.activity import activity_router

router = APIRouter(prefix="/api/v1")

router.include_router(health.router)
router.include_router(auth.router)
router.include_router(workspaces.router)
router.include_router(boards_router)
router.include_router(board_router)
router.include_router(column_router)
router.include_router(columns_router)
router.include_router(cards_router)
router.include_router(card_router)
router.include_router(labels_router)
router.include_router(label_router)
router.include_router(ws_router)
router.include_router(activity_router)
