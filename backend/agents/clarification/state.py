from typing import TypedDict, Any, Optional, List, Dict


class ClarificationState(TypedDict):
    session_id: str
    user_id: int
    user_message: str
    user_memories: List[str]
    requirements: Dict
    a2ui_response: Optional[Dict]
    is_complete: bool
    messages: List[Dict]
