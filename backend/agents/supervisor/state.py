from typing import TypedDict, Dict


class SupervisorState(TypedDict):
    session_id: str
    user_id: int
    requirements: Dict
    info_collection_done: bool
    planning_done: bool
    booking_done: bool
    scratchpad_content: Dict
