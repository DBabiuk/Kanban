import pytest
from httpx import AsyncClient


async def _setup(client: AsyncClient, email: str) -> tuple[str, str, str]:
    """Returns (token, workspace_id, board_id)."""
    reg = await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "User", "password": "secret123",
    })
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    ws = await client.post("/api/v1/workspaces", json={"name": "WS"}, headers=h)
    ws_id = ws.json()["id"]
    board = await client.post(f"/api/v1/workspaces/{ws_id}/boards", json={"title": "Board"}, headers=h)
    board_id = board.json()["id"]
    return token, ws_id, board_id


def _auth(token): return {"Authorization": f"Bearer {token}"}


async def _make_column(client, token, board_id, title="Col") -> str:
    r = await client.post(f"/api/v1/boards/{board_id}/columns", json={"title": title}, headers=_auth(token))
    return r.json()["id"]


@pytest.mark.asyncio(loop_scope="session")
class TestCardCRUD:
    async def test_create_card(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_create@example.com")
        col_id = await _make_column(client, token, board_id)
        resp = await client.post(
            f"/api/v1/columns/{col_id}/cards",
            json={"title": "My Card", "priority": "high"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My Card"
        assert data["priority"] == "high"
        assert data["order"] == 0

    async def test_card_auto_increment_order(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_order@example.com")
        col_id = await _make_column(client, token, board_id)
        for i in range(3):
            await client.post(
                f"/api/v1/columns/{col_id}/cards",
                json={"title": f"Card {i}"},
                headers=_auth(token),
            )
        board = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(token))
        col = next(c for c in board.json()["columns"] if c["id"] == col_id)
        assert [c["order"] for c in col["cards"]] == [0, 1, 2]

    async def test_get_card(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_get@example.com")
        col_id = await _make_column(client, token, board_id)
        created = await client.post(
            f"/api/v1/columns/{col_id}/cards", json={"title": "Get Me"}, headers=_auth(token)
        )
        card_id = created.json()["id"]
        resp = await client.get(f"/api/v1/cards/{card_id}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == card_id

    async def test_update_card(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_update@example.com")
        col_id = await _make_column(client, token, board_id)
        created = await client.post(
            f"/api/v1/columns/{col_id}/cards", json={"title": "Old"}, headers=_auth(token)
        )
        card_id = created.json()["id"]
        resp = await client.patch(
            f"/api/v1/cards/{card_id}",
            json={"title": "Updated", "priority": "urgent"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated"
        assert resp.json()["priority"] == "urgent"

    async def test_move_card_to_another_column(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_move@example.com")
        col1 = await _make_column(client, token, board_id, "Col1")
        col2 = await _make_column(client, token, board_id, "Col2")
        card = await client.post(
            f"/api/v1/columns/{col1}/cards", json={"title": "Move Me"}, headers=_auth(token)
        )
        card_id = card.json()["id"]
        resp = await client.patch(
            f"/api/v1/cards/{card_id}",
            json={"column_id": col2},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["column_id"] == col2

    async def test_delete_card(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "card_delete@example.com")
        col_id = await _make_column(client, token, board_id)
        card = await client.post(
            f"/api/v1/columns/{col_id}/cards", json={"title": "Del"}, headers=_auth(token)
        )
        card_id = card.json()["id"]
        resp = await client.delete(f"/api/v1/cards/{card_id}", headers=_auth(token))
        assert resp.status_code == 204


@pytest.mark.asyncio(loop_scope="session")
class TestLabels:
    async def test_create_and_list_labels(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "label_create@example.com")
        resp = await client.post(
            f"/api/v1/boards/{board_id}/labels",
            json={"name": "Bug", "color": "#ef4444"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "Bug"

        resp = await client.get(f"/api/v1/boards/{board_id}/labels", headers=_auth(token))
        assert len(resp.json()) == 1

    async def test_attach_detach_label(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "label_attach@example.com")
        col_id = await _make_column(client, token, board_id)
        card = await client.post(
            f"/api/v1/columns/{col_id}/cards", json={"title": "Card"}, headers=_auth(token)
        )
        card_id = card.json()["id"]

        label = await client.post(
            f"/api/v1/boards/{board_id}/labels",
            json={"name": "Feature", "color": "#3b82f6"},
            headers=_auth(token),
        )
        label_id = label.json()["id"]

        resp = await client.post(f"/api/v1/cards/{card_id}/labels/{label_id}", headers=_auth(token))
        assert resp.status_code == 200
        assert any(l["id"] == label_id for l in resp.json()["labels"])

        resp = await client.delete(f"/api/v1/cards/{card_id}/labels/{label_id}", headers=_auth(token))
        assert resp.status_code == 200
        assert not any(l["id"] == label_id for l in resp.json()["labels"])


@pytest.mark.asyncio(loop_scope="session")
class TestAssignees:
    async def test_assign_and_unassign(self, client: AsyncClient):
        token, ws_id, board_id = await _setup(client, "assign_owner@example.com")

        # Register second user and invite to workspace
        reg2 = await client.post("/api/v1/auth/register", json={
            "email": "assign_user@example.com", "full_name": "User 2", "password": "secret123",
        })
        user2_id = reg2.json()["user"]["id"]
        await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "assign_user@example.com", "role": "member"},
            headers=_auth(token),
        )

        col_id = await _make_column(client, token, board_id)
        card = await client.post(
            f"/api/v1/columns/{col_id}/cards", json={"title": "Task"}, headers=_auth(token)
        )
        card_id = card.json()["id"]

        resp = await client.post(
            f"/api/v1/cards/{card_id}/assignees/{user2_id}", headers=_auth(token)
        )
        assert resp.status_code == 200
        assert any(u["id"] == user2_id for u in resp.json()["assignees"])

        resp = await client.delete(
            f"/api/v1/cards/{card_id}/assignees/{user2_id}", headers=_auth(token)
        )
        assert resp.status_code == 200
        assert not any(u["id"] == user2_id for u in resp.json()["assignees"])


@pytest.mark.asyncio(loop_scope="session")
class TestCardReorder:
    async def test_reorder_within_column(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "reorder_same@example.com")
        col_id = await _make_column(client, token, board_id)
        card_ids = []
        for t in ["A", "B", "C"]:
            r = await client.post(
                f"/api/v1/columns/{col_id}/cards",
                json={"title": t},
                headers=_auth(token),
            )
            card_ids.append(r.json()["id"])

        # Reverse the order: C=0, B=1, A=2
        payload = {
            "cards": [
                {"id": card_ids[2], "column_id": col_id, "order": 0},
                {"id": card_ids[1], "column_id": col_id, "order": 1},
                {"id": card_ids[0], "column_id": col_id, "order": 2},
            ]
        }
        resp = await client.patch(
            f"/api/v1/boards/{board_id}/cards/reorder",
            json=payload,
            headers=_auth(token),
        )
        assert resp.status_code == 204

        board_data = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(token))
        col = next(c for c in board_data.json()["columns"] if c["id"] == col_id)
        assert [c["id"] for c in col["cards"]] == [card_ids[2], card_ids[1], card_ids[0]]

    async def test_reorder_moves_card_between_columns(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "reorder_move@example.com")
        col1 = await _make_column(client, token, board_id, "Todo")
        col2 = await _make_column(client, token, board_id, "Done")
        card = await client.post(
            f"/api/v1/columns/{col1}/cards",
            json={"title": "Move Me"},
            headers=_auth(token),
        )
        card_id = card.json()["id"]

        resp = await client.patch(
            f"/api/v1/boards/{board_id}/cards/reorder",
            json={"cards": [{"id": card_id, "column_id": col2, "order": 0}]},
            headers=_auth(token),
        )
        assert resp.status_code == 204

        board_data = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(token))
        todo_col = next(c for c in board_data.json()["columns"] if c["id"] == col1)
        done_col = next(c for c in board_data.json()["columns"] if c["id"] == col2)
        assert not any(c["id"] == card_id for c in todo_col["cards"])
        assert any(c["id"] == card_id for c in done_col["cards"])

    async def test_reorder_rejects_foreign_column(self, client: AsyncClient):
        token, _, board_id = await _setup(client, "reorder_foreign@example.com")
        col_id = await _make_column(client, token, board_id)
        card = await client.post(
            f"/api/v1/columns/{col_id}/cards",
            json={"title": "Card"},
            headers=_auth(token),
        )
        card_id = card.json()["id"]

        foreign_col_id = "00000000-0000-0000-0000-000000000001"
        resp = await client.patch(
            f"/api/v1/boards/{board_id}/cards/reorder",
            json={"cards": [{"id": card_id, "column_id": foreign_col_id, "order": 0}]},
            headers=_auth(token),
        )
        assert resp.status_code == 400

    async def test_reorder_requires_member_role(self, client: AsyncClient):
        owner_tok, _, ws_id, board_id = await _setup(
            client, "reorder_perm_owner@example.com"
        )
        col_id = await _make_column(client, owner_tok, board_id)
        card = await client.post(
            f"/api/v1/columns/{col_id}/cards",
            json={"title": "Card"},
            headers=_auth(owner_tok),
        )
        card_id = card.json()["id"]

        # Register viewer and try to reorder
        reg2 = await client.post("/api/v1/auth/register", json={
            "email": "reorder_viewer@example.com",
            "full_name": "Viewer",
            "password": "secret123",
        })
        viewer_tok = reg2.json()["access_token"]
        await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "reorder_viewer@example.com", "role": "viewer"},
            headers=_auth(owner_tok),
        )

        resp = await client.patch(
            f"/api/v1/boards/{board_id}/cards/reorder",
            json={"cards": [{"id": card_id, "column_id": col_id, "order": 0}]},
            headers=_auth(viewer_tok),
        )
        assert resp.status_code == 403
