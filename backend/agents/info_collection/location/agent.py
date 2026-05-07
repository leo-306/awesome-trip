from typing import Dict, List
from agents.info_collection.state import InfoCollectionState
from agents.scratchpad.manager import scratchpad

try:
    from langgraph.types import Send
except ImportError:
    from langgraph.constants import Send


def init_location_scratchpad(state: InfoCollectionState) -> Dict:
    scratchpad.write(
        state["session_id"], "location_agent",
        f"# {state['destination']} POI 收集\n\n## 已收集\n\n## 待收集\n"
        + "\n".join(f"- [ ] {z}" for z in state["zones"]) + "\n"
    )
    return {"location_results": []}


def fork_location_search(state: InfoCollectionState) -> List[Send]:
    return [
        Send("location_fork", {
            "session_id": state["session_id"],
            "zone_name": zone,
            "destination": state["destination"],
            "search_type": "location",
        })
        for zone in state["zones"]
    ]
