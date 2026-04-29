import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.memory import AgentMemory
from services.memory_store import MemoryStore


@pytest.fixture(scope="module")
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()


def test_save_raw(db):
    store = MemoryStore(db)
    mem = store.save_raw(session_id="s1", agent_type="content", content="大理攻略内容", token_count=100)
    assert mem.id is not None
    assert mem.type == "raw"


def test_save_summary(db):
    store = MemoryStore(db)
    raw1 = store.save_raw("s2", "content", "原始内容1", 50)
    raw2 = store.save_raw("s2", "content", "原始内容2", 50)
    summary = store.save_summary("s2", "content", "摘要内容", raw1.id, raw2.id)
    assert summary.type == "summary"
    assert summary.covers_from == raw1.id
    assert summary.covers_to == raw2.id


def test_get_context(db):
    store = MemoryStore(db)
    store.save_raw("s3", "content", "原始A", 30)
    summary = store.save_summary("s3", "content", "摘要X", 1, 1)
    store.save_raw("s3", "content", "原始B（summary后）", 30)
    context = store.get_context("s3", "content")
    assert "摘要X" in context
    assert "原始B" in context
    assert "原始A" not in context
