from typing import TypedDict, List


class ItineraryState(TypedDict):
    session_id: str
    trip_id: int
    requirements: dict
    content_summary: str
    location_summary: str
    user_memories: List[str]
    itinerary_days: List[dict]
    is_complete: bool
