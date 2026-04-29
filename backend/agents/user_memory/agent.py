import json
from typing import List
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session
from db.models.user import UserMemory
from config.settings import get_settings

settings = get_settings()

MEMORY_PROMPT = """你是用户偏好分析助手。分析以下对话，提炼用户的旅行偏好、习惯和禁忌。

对话内容：
{conversation}

已有记忆（避免重复）：
{existing_memories}

请输出 JSON 数组，每项包含 category（preference/habit/restriction/interest）、content、confidence（0-1）：
[
  {{"category": "preference", "content": "偏好靠窗座位", "confidence": 0.9}}
]

如果没有新信息，输出空数组 []。只输出 JSON，不要其他内容。"""


def run_user_memory_agent(db: Session, user_id: int, session_id: str, conversation: str) -> None:
    """异步运行，不抛异常，失败静默处理"""
    try:
        existing = db.query(UserMemory).filter(UserMemory.user_id == user_id).all()
        existing_str = "\n".join(f"[{m.category}] {m.content}" for m in existing) or "暂无"

        llm = ChatAnthropic(
            model="claude-haiku-4-5",
            anthropic_api_key=settings.anthropic_api_key,
            max_tokens=1024,
        )

        prompt = MEMORY_PROMPT.format(conversation=conversation, existing_memories=existing_str)
        response = llm.invoke([HumanMessage(content=prompt)])

        try:
            memories = json.loads(response.content)
        except (json.JSONDecodeError, AttributeError):
            return

        if not isinstance(memories, list):
            return

        existing_contents = [m.content for m in existing]
        for item in memories:
            if not isinstance(item, dict) or not item.get("content"):
                continue
            if item["content"] in existing_contents:
                continue
            mem = UserMemory(
                user_id=user_id,
                category=item.get("category", "preference"),
                content=item["content"],
                confidence=float(item.get("confidence", 1.0)),
                source_session=session_id,
            )
            db.add(mem)

        db.commit()

    except Exception:
        pass
