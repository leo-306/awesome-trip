import json
import re
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from agents.clarification.state import ClarificationState
from agents.clarification.prompts import SYSTEM_PROMPT
from config.settings import get_settings

settings = get_settings()


def generate_form_node(state: ClarificationState) -> ClarificationState:
    """调用 Claude 分析需求，生成 A2UI 表单 JSON"""
    llm = ChatAnthropic(
        model="claude-haiku-4-5",
        anthropic_api_key=settings.anthropic_api_key,
        max_tokens=2048,
    )

    memories_str = "\n".join(state["user_memories"]) if state["user_memories"] else "暂无"
    system = SYSTEM_PROMPT.format(user_memories=memories_str)

    messages = state["messages"] + [
        {"role": "user", "content": state["user_message"]}
    ]

    lc_messages = [SystemMessage(content=system)]
    for m in messages:
        if m["role"] == "user":
            lc_messages.append(HumanMessage(content=m["content"]))
        else:
            lc_messages.append(AIMessage(content=m["content"]))

    response = llm.invoke(lc_messages)
    raw = response.content

    # 解析 JSON 输出
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group()) if match else {}

    updated_messages = messages + [{"role": "assistant", "content": raw}]

    return {
        **state,
        "a2ui_response": parsed.get("a2ui"),
        "requirements": {**state.get("requirements", {}), **parsed.get("requirements", {})},
        "is_complete": parsed.get("is_complete", False),
        "messages": updated_messages,
    }
