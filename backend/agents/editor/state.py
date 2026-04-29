from typing import TypedDict, List


class EditorState(TypedDict):
    session_id: str
    trip_id: int
    user_instruction: str
    current_itinerary: List[dict]
    updated_days: List[dict]
    a2ui_updates: List[dict]
    is_complete: bool
