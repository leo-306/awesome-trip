import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User
from db.models.trip import TripSession
from services.session import create_session, get_session


@pytest.fixture(scope="module")
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    user = User(username="u1", email="u1@test.com", password_hash="h")
    s.add(user)
    s.commit()
    yield s, user.id
    s.close()


def test_create_and_get_session(db_session):
    db, user_id = db_session
    sess = create_session(db, user_id=user_id)
    assert sess.id is not None
    fetched = get_session(db, sess.id)
    assert fetched.user_id == user_id


def test_session_id_is_uuid(db_session):
    db, user_id = db_session
    sess = create_session(db, user_id=user_id)
    import uuid
    uuid.UUID(sess.id)  # 不抛异常即通过
