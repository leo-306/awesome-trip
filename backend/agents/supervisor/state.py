from typing import TypedDict, Dict, Optional


class SupervisorState(TypedDict):
    session_id: str
    user_id: int
    trip_id: Optional[int]
    requirements: Dict
    info_collection_done: bool
    planning_done: bool
    booking_done: bool
    scratchpad_content: Dict
