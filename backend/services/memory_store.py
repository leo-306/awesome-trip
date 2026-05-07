from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from db.models.memory import AgentMemory


class MemoryStore:
    def __init__(self, db: Session):
        self.db = db

    def save_raw(self, session_id: str, agent_type: str, content: str, token_count: Optional[int] = None) -> AgentMemory:
        mem = AgentMemory(
            session_id=session_id,
            agent_type=agent_type,
            type="raw",
            content=content,
            token_count=token_count,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def save_summary(
        self,
        session_id: str,
        agent_type: str,
        content: str,
        covers_from: int,
        covers_to: int,
        token_count: Optional[int] = None,
    ) -> AgentMemory:
        mem = AgentMemory(
            session_id=session_id,
            agent_type=agent_type,
            type="summary",
            content=content,
            token_count=token_count,
            covers_from=covers_from,
            covers_to=covers_to,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def get_context(self, session_id: str, agent_type: str) -> str:
        """返回最新 summary 内容 + summary 之后的 raw 记录，拼接为上下文字符串。"""
        # 找最新 summary
        stmt = (
            select(AgentMemory)
            .where(
                AgentMemory.session_id == session_id,
                AgentMemory.agent_type == agent_type,
                AgentMemory.type == "summary",
            )
            .order_by(AgentMemory.id.desc())
            .limit(1)
        )
        latest_summary = self.db.execute(stmt).scalar_one_or_none()

        parts = []
        if latest_summary:
            parts.append(latest_summary.content)
            # 获取 summary 之后的 raw 记录
            raw_stmt = (
                select(AgentMemory)
                .where(
                    AgentMemory.session_id == session_id,
                    AgentMemory.agent_type == agent_type,
                    AgentMemory.type == "raw",
                    AgentMemory.id > latest_summary.id,
                )
                .order_by(AgentMemory.id.asc())
            )
            raw_records = self.db.execute(raw_stmt).scalars().all()
            for r in raw_records:
                parts.append(r.content)
        else:
            # 无 summary，返回所有 raw
            raw_stmt = (
                select(AgentMemory)
                .where(
                    AgentMemory.session_id == session_id,
                    AgentMemory.agent_type == agent_type,
                    AgentMemory.type == "raw",
                )
                .order_by(AgentMemory.id.asc())
            )
            raw_records = self.db.execute(raw_stmt).scalars().all()
            for r in raw_records:
                parts.append(r.content)

        return "\n".join(parts)
