import pytest


def get_token(client):
    client.post("/api/auth/register", json={
        "username": "itin_api_user", "email": "itin_api@test.com", "password": "pass1234"
    })
    resp = client.post("/api/auth/login", json={"email": "itin_api@test.com", "password": "pass1234"})
    return resp.json()["access_token"]


def test_get_itinerary_not_found(client):
    token = get_token(client)
    resp = client.get("/api/trips/99999/itinerary", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 404


def test_get_itinerary_returns_list(client, db):
    from db.models.user import User
    from db.models.trip import Trip, Itinerary

    token = get_token(client)
    user = db.query(User).filter(User.email == "itin_api@test.com").first()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()

    itin = Itinerary(
        trip_id=trip.id, day_index=1,
        content={
            "day": 1, "date": "2026-05-01",
            "waypoints": [{"name": "大理古城", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
            "schedule": {"morning": "游览", "afternoon": "骑行", "evening": "晚餐"},
        },
    )
    db.add(itin)
    db.commit()

    resp = client.get(f"/api/trips/{trip.id}/itinerary",
                      headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert data[0]["day_index"] == 1
    assert "waypoints" in data[0]["content"]
