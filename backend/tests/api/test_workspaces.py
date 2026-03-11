import pytest
from httpx import AsyncClient


async def _register(client: AsyncClient, email: str, name: str = "User") -> str:
    """Helper — returns access token."""
    resp = await client.post("/api/v1/auth/register", json={
        "email": email, "full_name": name, "password": "secret123",
    })
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio(loop_scope="session")
class TestWorkspaceCRUD:
    async def test_create_workspace(self, client: AsyncClient):
        token = await _register(client, "ws_create@example.com")
        resp = await client.post(
            "/api/v1/workspaces",
            json={"name": "My Workspace"},
            headers=_auth(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "My Workspace"
        assert data["slug"] == "my-workspace"
        assert data["my_role"] == "owner"
        assert len(data["members"]) == 1

    async def test_list_workspaces(self, client: AsyncClient):
        token = await _register(client, "ws_list@example.com")
        await client.post("/api/v1/workspaces", json={"name": "WS1"}, headers=_auth(token))
        await client.post("/api/v1/workspaces", json={"name": "WS2"}, headers=_auth(token))
        resp = await client.get("/api/v1/workspaces", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_get_workspace(self, client: AsyncClient):
        token = await _register(client, "ws_get@example.com")
        created = await client.post(
            "/api/v1/workspaces", json={"name": "Get WS"}, headers=_auth(token)
        )
        ws_id = created.json()["id"]
        resp = await client.get(f"/api/v1/workspaces/{ws_id}", headers=_auth(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == ws_id

    async def test_update_workspace(self, client: AsyncClient):
        token = await _register(client, "ws_update@example.com")
        created = await client.post(
            "/api/v1/workspaces", json={"name": "Old Name"}, headers=_auth(token)
        )
        ws_id = created.json()["id"]
        resp = await client.patch(
            f"/api/v1/workspaces/{ws_id}",
            json={"name": "New Name"},
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "New Name"
        assert resp.json()["slug"] == "new-name"

    async def test_delete_workspace(self, client: AsyncClient):
        token = await _register(client, "ws_delete@example.com")
        created = await client.post(
            "/api/v1/workspaces", json={"name": "Delete Me"}, headers=_auth(token)
        )
        ws_id = created.json()["id"]
        resp = await client.delete(f"/api/v1/workspaces/{ws_id}", headers=_auth(token))
        assert resp.status_code == 204

    async def test_non_member_cannot_access(self, client: AsyncClient):
        owner_token = await _register(client, "ws_owner_perm@example.com")
        other_token = await _register(client, "ws_other_perm@example.com")
        created = await client.post(
            "/api/v1/workspaces", json={"name": "Private WS"}, headers=_auth(owner_token)
        )
        ws_id = created.json()["id"]
        resp = await client.get(f"/api/v1/workspaces/{ws_id}", headers=_auth(other_token))
        assert resp.status_code == 403


@pytest.mark.asyncio(loop_scope="session")
class TestMemberManagement:
    async def test_invite_member(self, client: AsyncClient):
        owner_token = await _register(client, "inv_owner@example.com")
        await _register(client, "inv_guest@example.com", "Guest")

        created = await client.post(
            "/api/v1/workspaces", json={"name": "Invite WS"}, headers=_auth(owner_token)
        )
        ws_id = created.json()["id"]

        resp = await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "inv_guest@example.com", "role": "member"},
            headers=_auth(owner_token),
        )
        assert resp.status_code == 201
        assert resp.json()["role"] == "member"

    async def test_member_can_view_but_not_delete(self, client: AsyncClient):
        owner_token = await _register(client, "rbac_owner@example.com")
        member_token = await _register(client, "rbac_member@example.com")

        created = await client.post(
            "/api/v1/workspaces", json={"name": "RBAC WS"}, headers=_auth(owner_token)
        )
        ws_id = created.json()["id"]

        await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "rbac_member@example.com", "role": "member"},
            headers=_auth(owner_token),
        )

        # member can GET
        resp = await client.get(f"/api/v1/workspaces/{ws_id}", headers=_auth(member_token))
        assert resp.status_code == 200

        # member cannot DELETE
        resp = await client.delete(f"/api/v1/workspaces/{ws_id}", headers=_auth(member_token))
        assert resp.status_code == 403

    async def test_remove_member(self, client: AsyncClient):
        owner_token = await _register(client, "rm_owner@example.com")
        guest_data = await _register(client, "rm_guest@example.com")

        created = await client.post(
            "/api/v1/workspaces", json={"name": "Remove WS"}, headers=_auth(owner_token)
        )
        ws_id = created.json()["id"]

        invite = await client.post(
            f"/api/v1/workspaces/{ws_id}/members",
            json={"email": "rm_guest@example.com", "role": "viewer"},
            headers=_auth(owner_token),
        )
        guest_user_id = invite.json()["user"]["id"]

        resp = await client.delete(
            f"/api/v1/workspaces/{ws_id}/members/{guest_user_id}",
            headers=_auth(owner_token),
        )
        assert resp.status_code == 204
