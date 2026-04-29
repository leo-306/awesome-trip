def test_register(client):
    resp = client.post("/api/auth/register", json={
        "username": "alice",
        "email": "alice@example.com",
        "password": "password123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "alice"
    assert "id" in data


def test_register_duplicate_email(client):
    client.post("/api/auth/register", json={
        "username": "bob",
        "email": "bob@example.com",
        "password": "password123",
    })
    resp = client.post("/api/auth/register", json={
        "username": "bob2",
        "email": "bob@example.com",
        "password": "password456",
    })
    assert resp.status_code == 400


def test_login(client):
    client.post("/api/auth/register", json={
        "username": "carol",
        "email": "carol@example.com",
        "password": "mypassword",
    })
    resp = client.post("/api/auth/login", json={
        "email": "carol@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    resp = client.post("/api/auth/login", json={
        "email": "carol@example.com",
        "password": "wrongpassword",
    })
    assert resp.status_code == 401


def test_me(client):
    client.post("/api/auth/register", json={
        "username": "dave",
        "email": "dave@example.com",
        "password": "davepass",
    })
    login = client.post("/api/auth/login", json={
        "email": "dave@example.com",
        "password": "davepass",
    })
    token = login.json()["access_token"]
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "dave"


def test_me_no_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 403
