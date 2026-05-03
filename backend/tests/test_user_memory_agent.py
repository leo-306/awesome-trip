import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User, UserMemory
from agents.user_memory.agent import run_user_memory_agent


@pytest.fixture(scope="module")
def db_with_user():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(username="mem_user", email="mem@test.com", password_hash="h")
    db.add(user)
    db.commit()
    yield db, user.id
    db.close()


@patch("agents.user_memory.agent.ChatAnthropic")
def test_agent_saves_memories(mock_llm_class, db_with_user):
    db, user_id = db_with_user
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(
        content='[{"category": "preference", "content": "偏好靠窗座位", "confidence": 0.9}, '
                '{"category": "restriction", "content": "不吃辣", "confidence": 1.0}]'
    )

    run_user_memory_agent(
        db=db,
        user_id=user_id,
        session_id="sess-mem",
        conversation="用户说：我要靠窗的座位，另外我不吃辣",
    )

    memories = db.query(UserMemory).filter(UserMemory.user_id == user_id).all()
    assert len(memories) >= 2
    contents = [m.content for m in memories]
    assert any("靠窗" in c for c in contents)


@patch("agents.user_memory.agent.ChatAnthropic")
def test_agent_handles_invalid_json(mock_llm_class, db_with_user):
    db, user_id = db_with_user
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="无法解析的内容")
    # 不应抛异常
    run_user_memory_agent(
        db=db,
        user_id=user_id,
        session_id="sess-mem-2",
        conversation="测试",
    )
