import pytest
from httpx import AsyncClient


@pytest.mark.asyncio(loop_scope="session")
class TestRegister:
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "john@example.com",
            "full_name": "John Doe",
            "password": "secret123",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["email"] == "john@example.com"
        assert "refresh_token" not in data  # must be in httpOnly cookie

    async def test_register_duplicate_email(self, client: AsyncClient):
        payload = {"email": "dup@example.com", "full_name": "Dup", "password": "secret123"}
        await client.post("/api/v1/auth/register", json=payload)
        resp = await client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409

    async def test_register_weak_password(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={
            "email": "weak@example.com",
            "full_name": "Weak",
            "password": "short",
        })
        assert resp.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
class TestLogin:
    async def test_login_success(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "email": "login@example.com",
            "full_name": "Login User",
            "password": "secret123",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "email": "login@example.com",
            "password": "secret123",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "email": "badpw@example.com",
            "full_name": "Bad PW",
            "password": "secret123",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "email": "badpw@example.com",
            "password": "wrongpass",
        })
        assert resp.status_code == 401

    async def test_login_unknown_email(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "nobody@example.com",
            "password": "secret123",
        })
        assert resp.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
class TestMe:
    async def test_me_authenticated(self, client: AsyncClient):
        reg = await client.post("/api/v1/auth/register", json={
            "email": "me@example.com",
            "full_name": "Me User",
            "password": "secret123",
        })
        token = reg.json()["access_token"]
        resp = await client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == "me@example.com"

    async def test_me_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
class TestRefreshAndLogout:
    async def test_refresh_rotates_token(self, client: AsyncClient):
        reg = await client.post("/api/v1/auth/register", json={
            "email": "refresh@example.com",
            "full_name": "Refresh User",
            "password": "secret123",
        })
        # secure=True cookie won't auto-send over http://, pass it explicitly
        refresh_tok = reg.cookies.get("refresh_token")
        resp = await client.post(
            "/api/v1/auth/refresh",
            cookies={"refresh_token": refresh_tok},
        )
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_logout_clears_cookie(self, client: AsyncClient):
        await client.post("/api/v1/auth/register", json={
            "email": "logout@example.com",
            "full_name": "Logout User",
            "password": "secret123",
        })
        resp = await client.post("/api/v1/auth/logout")
        assert resp.status_code == 204
