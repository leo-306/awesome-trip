import json
import re
from typing import Dict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from agents.itinerary.state import ItineraryState
from agents.itinerary.prompts import ITINERARY_PROMPT
from agents.scratchpad.manager import scratchpad
from config.settings import get_settings

settings = get_settings()


def generate_itinerary_node(state: ItineraryState) -> Dict:
    content_summary = scratchpad.get_collected_summary(state["session_id"], "content_agent")
    location_summary = scratchpad.get_collected_summary(state["session_id"], "location_agent")

    req = state["requirements"]
    memories_str = "\n".join(state["user_memories"]) if state["user_memories"] else "暂无偏好记录"

    prompt = ITINERARY_PROMPT.format(
        requirements=json.dumps(req, ensure_ascii=False, indent=2),
        user_memories=memories_str,
        content_summary=content_summary or "暂无内容数据",
        location_summary=location_summary or "暂无 POI 数据",
    )

    llm = ChatAnthropic(
        model="claude-opus-4-5",
        anthropic_api_key=settings.anthropic_api_key,
        max_tokens=8192,
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content

    try:
        days = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        days = json.loads(match.group()) if match else []

    return {
        "itinerary_days": days,
        "content_summary": content_summary,
        "location_summary": location_summary,
        "is_complete": len(days) > 0,
    }
