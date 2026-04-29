import json
from typing import List, Dict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage
from agents.info_collection.state import InfoCollectionState
from agents.scratchpad.manager import scratchpad
from config.settings import get_settings

try:
    from langgraph.types import Send
except ImportError:
    from langgraph.constants import Send

settings = get_settings()

ZONE_DETECT_PROMPT = """你是旅行规划助手。目的地：{destination}

请分析该目的地，识别出 2-5 个值得独立搜索的片区或主题（如景区、古镇、湖泊、美食街等）。
只输出 JSON 数组，例如：["大理古城", "洱海", "苍山", "双廊古镇"]
不要输出其他内容。"""


def detect_zones_node(state: InfoCollectionState) -> Dict:
    """分析目的地，识别片区列表"""
    llm = ChatAnthropic(
        model="claude-haiku-4-5",
        anthropic_api_key=settings.anthropic_api_key,
        max_tokens=256,
    )
    resp = llm.invoke([
        SystemMessage(content=ZONE_DETECT_PROMPT.format(destination=state["destination"]))
    ])
    try:
        zones = json.loads(resp.content)
    except Exception:
        zones = [state["destination"]]

    scratchpad.write(
        state["session_id"], "content_agent",
        f"# {state['destination']} 内容收集\n\n## 已收集\n\n## 待收集\n"
        + "\n".join(f"- [ ] {z}" for z in zones) + "\n"
    )

    return {"zones": zones}


def fork_content_search(state: InfoCollectionState) -> List[Send]:
    """动态 fork：为每个片区发送并行搜索任务"""
    return [
        Send("content_fork", {
            "session_id": state["session_id"],
            "zone_name": zone,
            "destination": state["destination"],
            "search_type": "content",
        })
        for zone in state["zones"]
    ]


def collect_content_results(state: InfoCollectionState) -> Dict:
    return {"is_complete": True}
