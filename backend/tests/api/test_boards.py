import pytest
from httpx import AsyncClient


async def _setup(client: AsyncClient, email: str) -> tuple[str, str]:
    """Returns (token, workspace_id)."""
    reg = await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "User", "password": "secret123",
    })
    token = reg.json()["access_token"]
    ws = await client.post(
        "/api/v1/workspaces", json={"name": "Test WS"},
        headers={"Authorization": f"Bearer {token}"},
    )
    return token, ws.json()["id"]


def _auth(token): return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio(loop_scope="session")
class TestBoardCRUD:
    async def test_create_board(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_create@example.com")
        resp = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": "My Board", "description": "desc"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My Board"
        assert data["columns"] == []

    async def test_list_boards(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_list@example.com")
        for i in range(3):
            await client.post(
                f"/api/v1/workspaces/{ws_id}/boards",
                json={"title": f"Board {i}"},
                headers=_auth(token),
            )
        resp = await client.get(f"/api/v1/workspaces/{ws_id}/boards", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 3

    async def test_get_board(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_get@example.com")
        created = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": "Get Board"},
            headers=_auth(token),
        )
        board_id = created.json()["id"]
        resp = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == board_id

    async def test_update_board(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_update@example.com")
        created = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": "Old Title"},
            headers=_auth(token),
        )
        board_id = created.json()["id"]
        resp = await client.patch(
            f"/api/v1/boards/{board_id}",
            json={"title": "New Title"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "New Title"

    async def test_delete_board(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_delete@example.com")
        created = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": "Delete Board"},
            headers=_auth(token),
        )
        board_id = created.json()["id"]
        resp = await client.delete(f"/api/v1/boards/{board_id}", headers=_auth(token))
        assert resp.status_code == 204

    async def test_non_member_cannot_access_board(self, client: AsyncClient):
        token, ws_id = await _setup(client, "board_perm_owner@example.com")
        other_reg = await client.post("/api/v1/auth/register", json={
            "email": "board_perm_other@example.com", "full_name": "Other", "password": "secret123",
        })
        other_token = other_reg.json()["access_token"]

        created = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": "Private Board"},
            headers=_auth(token),
        )
        board_id = created.json()["id"]
        resp = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(other_token))
        assert resp.status_code == 403


@pytest.mark.asyncio(loop_scope="session")
class TestColumnCRUD:
    async def _create_board(self, client, token, ws_id, title="Board") -> str:
        resp = await client.post(
            f"/api/v1/workspaces/{ws_id}/boards",
            json={"title": title},
            headers=_auth(token),
        )
        return resp.json()["id"]

    async def test_create_column(self, client: AsyncClient):
        token, ws_id = await _setup(client, "col_create@example.com")
        board_id = await self._create_board(client, token, ws_id)
        resp = await client.post(
            f"/api/v1/boards/{board_id}/columns",
            json={"title": "To Do", "color": "#3b82f6"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "To Do"
        assert data["order"] == 0

    async def test_columns_auto_increment_order(self, client: AsyncClient):
        token, ws_id = await _setup(client, "col_order@example.com")
        board_id = await self._create_board(client, token, ws_id)
        for name in ["Todo", "In Progress", "Done"]:
            await client.post(
                f"/api/v1/boards/{board_id}/columns",
                json={"title": name},
                headers=_auth(token),
            )
        board = await client.get(f"/api/v1/boards/{board_id}", headers=_auth(token))
        orders = [c["order"] for c in board.json()["columns"]]
        assert orders == [0, 1, 2]

    async def test_update_column(self, client: AsyncClient):
        token, ws_id = await _setup(client, "col_update@example.com")
        board_id = await self._create_board(client, token, ws_id)
        col = await client.post(
            f"/api/v1/boards/{board_id}/columns",
            json={"title": "Old"},
            headers=_auth(token),
        )
        col_id = col.json()["id"]
        resp = await client.patch(
            f"/api/v1/columns/{col_id}",
            json={"title": "New", "color": "#ef4444"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "New"
        assert resp.json()["color"] == "#ef4444"

    async def test_delete_column(self, client: AsyncClient):
        token, ws_id = await _setup(client, "col_delete@example.com")
        board_id = await self._create_board(client, token, ws_id)
        col = await client.post(
            f"/api/v1/boards/{board_id}/columns",
            json={"title": "Temp"},
            headers=_auth(token),
        )
        col_id = col.json()["id"]
        resp = await client.delete(f"/api/v1/columns/{col_id}", headers=_auth(token))
        assert resp.status_code == 204

    async def test_reorder_columns(self, client: AsyncClient):
        token, ws_id = await _setup(client, "col_reorder@example.com")
        board_id = await self._create_board(client, token, ws_id)
        cols = []
        for name in ["A", "B", "C"]:
            r = await client.post(
                f"/api/v1/boards/{board_id}/columns",
                json={"title": name},
                headers=_auth(token),
            )
            cols.append(r.json())

        # Reverse order
        payload = {"columns": [
            {"id": cols[2]["id"], "order": 0},
            {"id": cols[1]["id"], "order": 1},
            {"id": cols[0]["id"], "order": 2},
        ]}
        resp = await client.patch(
            f"/api/v1/boards/{board_id}/columns/reorder",
            json=payload,
            headers=_auth(token),
        )
        assert resp.status_code == 200
        titles = [c["title"] for c in resp.json()]
        assert titles == ["C", "B", "A"]
