import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# 在导入 app 之前，先 patch db.base 的 engine 和 SessionLocal
import db.base as db_base

_test_engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
_TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)

db_base.engine = _test_engine
db_base.SessionLocal = _TestingSessionLocal

# 导入所有模型以确保 SQLAlchemy mapper 完整注册
from db.base import Base
import db.models.user  # noqa: F401
import db.models.trip  # noqa: F401
import db.models.memory  # noqa: F401
from api.main import app
from api.deps import get_db


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=_test_engine)
    yield
    Base.metadata.drop_all(bind=_test_engine)


@pytest.fixture
def db():
    session = _TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
