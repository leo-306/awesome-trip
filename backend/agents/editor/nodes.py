import json
import re
from typing import Dict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from agents.editor.state import EditorState
from config.settings import get_settings

settings = get_settings()

EDIT_PROMPT = """你是旅行行程编辑助手。用户想修改以下行程。

当前完整行程：
{current_itinerary}

用户修改指令：{instruction}

请只输出需要修改的天的 JSON 数组（未修改的天不要输出），格式与原行程完全相同。
同时输出 A2UI updateComponents 指令。

输出格式：
{{
  "updated_days": [{{...修改后的某天数据...}}],
  "a2ui_updates": [
    {{
      "id": "day-N",
      "type": "ItineraryCard",
      "props": {{修改后的 props}}
    }}
  ]
}}
"""


def edit_itinerary_node(state: EditorState) -> Dict:
    llm = ChatAnthropic(
        model="claude-opus-4-5",
        anthropic_api_key=settings.anthropic_api_key,
        max_tokens=4096,
    )

    prompt = EDIT_PROMPT.format(
        current_itinerary=json.dumps(state["current_itinerary"], ensure_ascii=False, indent=2),
        instruction=state["user_instruction"],
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group()) if match else {"updated_days": [], "a2ui_updates": []}

    return {
        "updated_days": parsed.get("updated_days", []),
        "a2ui_updates": parsed.get("a2ui_updates", []),
        "is_complete": True,
    }
