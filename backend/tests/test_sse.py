import pytest
from fastapi.testclient import TestClient
from api.main import app


def get_token(client):
    client.post("/api/auth/register", json={
        "username": "sse_user", "email": "sse@test.com", "password": "pass1234"
    })
    resp = client.post("/api/auth/login", json={"email": "sse@test.com", "password": "pass1234"})
    return resp.json()["access_token"]


def test_create_session(client):
    token = get_token(client)
    resp = client.post(
        "/api/chat/session",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert "session_id" in resp.json()


def test_stream_endpoint_registered(client):
    """验证 /api/stream/{session_id} 路由已注册：无效 session 返回 404 而非 405"""
    token = get_token(client)
    resp = client.get(
        "/api/stream/nonexistent-session-id",
        headers={"Authorization": f"Bearer {token}"},
    )
    # 404 = 路由已注册但 session 不存在；405 = 路由未注册
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Session not found"
