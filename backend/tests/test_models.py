import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User, UserMemory
from db.models.trip import Trip, TripSession, Itinerary, Booking
from db.models.memory import AgentMemory, Log


@pytest.fixture(scope="module")
def engine():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.rollback()
    s.close()


def test_create_user(session):
    user = User(username="test", email="test@example.com", password_hash="hash")
    session.add(user)
    session.flush()
    assert user.id is not None


def test_create_trip(session):
    user = User(username="trip_user", email="trip@example.com", password_hash="hash")
    session.add(user)
    session.flush()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    session.add(trip)
    session.flush()
    assert trip.id is not None


def test_create_agent_memory(session):
    mem = AgentMemory(
        session_id="sess-001",
        agent_type="clarification",
        type="raw",
        content="用户想去大理",
        token_count=10,
    )
    session.add(mem)
    session.flush()
    assert mem.id is not None
