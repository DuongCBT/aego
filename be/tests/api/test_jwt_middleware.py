import uuid

import httpx
import pytest

from app.factory import create_app
from config.settings import get_settings
from infrastructure.security.jwt_handler import create_access_token, create_refresh_token


@pytest.fixture
def client() -> httpx.AsyncClient:
    # ASGITransport does not run the lifespan: Mongo/Redis are never touched,
    # which is exactly what these middleware-only tests need.
    transport = httpx.ASGITransport(app=create_app())
    return httpx.AsyncClient(transport=transport, base_url="http://test")


async def test_protected_route_without_token_is_401(client):
    async with client:
        response = await client.get("/api/v1/policies")
    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_protected_route_with_garbage_token_is_401(client):
    async with client:
        response = await client.get(
            "/api/v1/policies", headers={"Authorization": "Bearer not-a-jwt"}
        )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


async def test_refresh_token_rejected_as_access_token(client):
    refresh = create_refresh_token(
        user_id=uuid.uuid4(), jti=uuid.uuid4().hex, settings=get_settings()
    )
    async with client:
        response = await client.get(
            "/api/v1/policies", headers={"Authorization": f"Bearer {refresh}"}
        )
    assert response.status_code == 401
    assert "token type" in response.json()["error"]["message"].lower()


async def test_valid_access_token_passes_middleware(client):
    """Middleware must let a valid access token through. The request then
    fails at the DB layer (no Postgres in unit tests) - anything other than
    401-from-middleware proves the middleware accepted it."""
    token = create_access_token(
        user_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        username="alice",
        roles=[],
        settings=get_settings(),
    )
    transport = httpx.ASGITransport(app=create_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        response = await c.get(
            "/api/v1/policies", headers={"Authorization": f"Bearer {token}"}
        )
    assert response.status_code != 401


async def test_health_and_docs_bypass_middleware(client):
    async with client:
        health = await client.head("/health")
        docs = await client.get("/docs")
    assert health.status_code == 200
    assert docs.status_code == 200


async def test_login_path_is_public(client):
    """No Authorization header: middleware must not 401 the login route.
    (422 = request validation reached the endpoint, i.e. middleware passed.)"""
    async with client:
        response = await client.post("/api/v1/auth/login", json={})
    assert response.status_code == 422
