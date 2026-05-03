import pytest
import uuid
from services.booking_store import BookingStore
from db.models.trip import Trip
from db.models.user import User


def _create_trip(db) -> int:
    uid = uuid.uuid4().hex[:8]
    user = User(email=f"bstore_{uid}@test.com", username=f"bstore_{uid}", password_hash="x")
    db.add(user)
    db.flush()
    trip = Trip(user_id=user.id, title="Test Trip")
    db.add(trip)
    db.flush()
    return trip.id


def test_save_flight(db):
    trip_id = _create_trip(db)
    store = BookingStore(db)
    booking = store.save(trip_id=trip_id, booking_type="flight",
                         provider="去哪儿", detail={"note": "test"})
    assert booking.id is not None
    assert booking.type == "flight"
    assert booking.status == "suggested"


def test_get_bookings(db):
    trip_id = _create_trip(db)
    store = BookingStore(db)
    store.save(trip_id=trip_id, booking_type="hotel",
               provider="携程", detail={"note": "hotel test"})
    bookings = store.get_all(trip_id)
    assert len(bookings) >= 1


def test_confirm_booking(db):
    trip_id = _create_trip(db)
    store = BookingStore(db)
    booking = store.save(trip_id=trip_id, booking_type="train",
                         provider="12306", detail={"note": "train test"})
    confirmed = store.confirm(booking.id)
    assert confirmed.status == "confirmed"
