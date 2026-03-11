import uuid
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import ActivityLog
from app.repositories.activity import ActivityRepository


async def _setup(client: AsyncClient, email: str) -> tuple[str, str, str, str]:
    """Returns (token, user_id, workspace_id, board_id)."""
    reg = await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "Tester", "password": "secret123",
    })
    data = reg.json()
    token = data["access_token"]
    user_id = data["user"]["id"]
    h = {"Authorization": f"Bearer {token}"}
    ws = await client.post("/api/v1/workspaces", json={"name": "WS"}, headers=h)
    ws_id = ws.json()["id"]
    board = await client.post(
        f"/api/v1/workspaces/{ws_id}/boards", json={"title": "Board"}, headers=h
    )
    board_id = board.json()["id"]
    return token, user_id, ws_id, board_id


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio(loop_scope="session")
class TestActivityEndpoint:
    async def test_empty_activity(self, client: AsyncClient):
        token, _, ws_id, board_id = await _setup(client, "act_empty@example.com")
        resp = await client.get(
            f"/api/v1/boards/{board_id}/activity", headers=_auth(token)
        )
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_activity_inserted_via_repo(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        token, user_id, ws_id, board_id = await _setup(client, "act_repo@example.com")
        # Insert directly — log_and_broadcast is mocked in conftest
        await ActivityRepository(db_session).create(
            board_id=uuid.UUID(board_id),
            user_id=uuid.UUID(user_id),
            entity_type="card",
            entity_id=uuid.uuid4(),
            action="card.created",
            meta={"title": "Test Card"},
        )
        # flush() was called inside create(); same session sees the data

        resp = await client.get(
            f"/api/v1/boards/{board_id}/activity", headers=_auth(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["action"] == "card.created"
        assert data[0]["entity_type"] == "card"
        assert data[0]["meta"] == {"title": "Test Card"}
        assert data[0]["actor"]["id"] == user_id

    async def test_activity_reverse_chronological(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        token, user_id, ws_id, board_id = await _setup(
            client, "act_order@example.com"
        )
        repo = ActivityRepository(db_session)
        # Use explicit timestamps to guarantee ordering
        t_base = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        actions = ["card.created", "card.updated", "card.deleted"]
        for i, action in enumerate(actions):
            entry = ActivityLog(
                board_id=uuid.UUID(board_id),
                user_id=uuid.UUID(user_id),
                entity_type="card",
                entity_id=uuid.uuid4(),
                action=action,
                meta={},
                created_at=t_base.replace(second=i),
            )
            db_session.add(entry)
        await db_session.flush()

        resp = await client.get(
            f"/api/v1/boards/{board_id}/activity", headers=_auth(token)
        )
        returned_actions = [e["action"] for e in resp.json()]
        # Newest first
        assert returned_actions == ["card.deleted", "card.updated", "card.created"]

    async def test_activity_pagination(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        token, user_id, ws_id, board_id = await _setup(
            client, "act_page@example.com"
        )
        repo = ActivityRepository(db_session)
        t_base = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        for i in range(5):
            entry = ActivityLog(
                board_id=uuid.UUID(board_id),
                user_id=uuid.UUID(user_id),
                entity_type="card",
                entity_id=uuid.uuid4(),
                action=f"action_{i}",
                meta={},
                created_at=t_base.replace(second=i),
            )
            db_session.add(entry)
        await db_session.flush()

        r1 = await client.get(
            f"/api/v1/boards/{board_id}/activity?limit=3&offset=0",
            headers=_auth(token),
        )
        r2 = await client.get(
            f"/api/v1/boards/{board_id}/activity?limit=3&offset=3",
            headers=_auth(token),
        )
        assert len(r1.json()) == 3
        assert len(r2.json()) == 2

    async def test_activity_requires_auth(self, client: AsyncClient):
        token, _, ws_id, board_id = await _setup(
            client, "act_noauth@example.com"
        )
        resp = await client.get(f"/api/v1/boards/{board_id}/activity")
        assert resp.status_code == 401

    async def test_activity_viewer_can_read(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        owner_tok, owner_id, ws_id, board_id = await _setup(
            client, "act_viewer_owner@example.com"
        )
        reg2 = await client.post("/api/v1/auth/register", json={
            "email": "act_viewer@example.com",
            "full_name": "Viewer",
            "password": "secret123",
        })
        viewer_tok = reg2.json()["access_token"]
        await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "act_viewer@example.com", "role": "viewer"},
            headers=_auth(owner_tok),
        )
        resp = await client.get(
            f"/api/v1/boards/{board_id}/activity", headers=_auth(viewer_tok)
        )
        assert resp.status_code == 200

    async def test_activity_non_member_forbidden(self, client: AsyncClient):
        owner_tok, _, ws_id, board_id = await _setup(
            client, "act_403_owner@example.com"
        )
        reg2 = await client.post("/api/v1/auth/register", json={
            "email": "act_403_other@example.com",
            "full_name": "Other",
            "password": "secret123",
        })
        other_tok = reg2.json()["access_token"]
        resp = await client.get(
            f"/api/v1/boards/{board_id}/activity", headers=_auth(other_tok)
        )
        assert resp.status_code == 403
