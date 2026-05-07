import uuid
from typing import Optional, List
from sqlalchemy.orm import Session as DBSession
from db.models.trip import TripSession
from db.models.user import UserMemory


def create_session(db: DBSession, user_id: int, trip_id: Optional[int] = None) -> TripSession:
    session = TripSession(
        id=str(uuid.uuid4()),
        user_id=user_id,
        trip_id=trip_id,
        current_node="clarification",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: DBSession, session_id: str) -> Optional[TripSession]:
    return db.query(TripSession).filter(TripSession.id == session_id).first()


def get_user_memories(db: DBSession, user_id: int) -> List[str]:
    """读取用户跨会话记忆，注入 Agent system prompt"""
    memories = (
        db.query(UserMemory)
        .filter(UserMemory.user_id == user_id)
        .order_by(UserMemory.updated_at.desc())
        .limit(20)
        .all()
    )
    return [f"[{m.category}] {m.content}" for m in memories]
