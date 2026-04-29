from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, String, Text, INT, Enum, TIMESTAMP, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base
from db.types import BigInt


class AgentMemory(Base):
    __tablename__ = "agent_memories"
    __table_args__ = (
        Index("idx_session_agent", "session_id", "agent_type"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    agent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    type: Mapped[str] = mapped_column(Enum("raw", "summary", "scratchpad_summary"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[Optional[int]] = mapped_column(INT, nullable=True)
    covers_from: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    covers_to: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class Log(Base):
    __tablename__ = "logs"
    __table_args__ = (
        Index("idx_session", "session_id"),
        Index("idx_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    session_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    agent_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    level: Mapped[str] = mapped_column(Enum("info", "warning", "error"))
    event: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
