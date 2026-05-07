import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User
from db.models.trip import Trip, Itinerary
from services.itinerary_store import ItineraryStore


@pytest.fixture(scope="module")
def db_with_trip():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(username="itin_user", email="itin@test.com", password_hash="h")
    db.add(user)
    db.commit()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()
    yield db, trip.id
    db.close()


def test_save_and_get_itinerary(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    day_content = {
        "day": 1, "date": "2026-05-01",
        "waypoints": [{"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
        "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"},
    }
    itin = store.save_day(trip_id=trip_id, day_index=1, date_str="2026-05-01", content=day_content)
    assert itin.id is not None
    assert itin.day_index == 1


def test_get_all_days(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    store.save_day(trip_id, 2, "2026-05-02", {"day": 2, "waypoints": [], "schedule": {}})
    days = store.get_all_days(trip_id)
    assert len(days) >= 2


def test_update_day(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    itin = store.save_day(trip_id, 3, "2026-05-03", {"day": 3, "waypoints": [], "schedule": {"morning": "原始内容"}})
    updated = store.update_day(itin.id, {"day": 3, "waypoints": [], "schedule": {"morning": "更新后内容"}})
    assert updated.content["schedule"]["morning"] == "更新后内容"
