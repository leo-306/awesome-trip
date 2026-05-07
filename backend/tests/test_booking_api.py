import uuid
import pytest
from db.models.user import User
from db.models.trip import Trip, Booking


def _register_and_login(client, db):
    uid = uuid.uuid4().hex[:8]
    username = f"booking_api_{uid}"
    email = f"booking_api_{uid}@test.com"
    resp = client.post("/api/auth/register", json={
        "username": username,
        "email": email,
        "password": "testpass123",
    })
    assert resp.status_code in (200, 201)
    resp = client.post("/api/auth/login", json={
        "email": email,
        "password": "testpass123",
    })
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return token, email


def test_get_bookings(client, db):
    token, _ = _register_and_login(client, db)

    # 找到刚创建的用户
    user = db.query(User).filter(User.email.like("booking_api_%")).order_by(User.id.desc()).first()
    trip = Trip(user_id=user.id, title="API Test Trip")
    db.add(trip)
    db.flush()

    booking = Booking(trip_id=trip.id, type="flight", provider="去哪儿",
                      detail={"note": "test"}, status="suggested")
    db.add(booking)
    db.commit()

    resp = client.get(
        f"/api/trips/{trip.id}/bookings",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["type"] == "flight"


def test_confirm_booking(client, db):
    token, _ = _register_and_login(client, db)

    user = db.query(User).filter(User.email.like("booking_api_%")).order_by(User.id.desc()).first()
    trip = Trip(user_id=user.id, title="Confirm Test Trip")
    db.add(trip)
    db.flush()

    booking = Booking(trip_id=trip.id, type="hotel", provider="携程",
                      detail={"note": "hotel"}, status="suggested")
    db.add(booking)
    db.commit()
    db.refresh(booking)

    resp = client.patch(
        f"/api/bookings/{booking.id}/confirm",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "confirmed"
