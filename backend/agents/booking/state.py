from typing import TypedDict, Annotated, List, Optional, Dict, Any
import operator


class BookingResult(TypedDict):
    type: str
    provider: str
    detail: Dict[str, Any]
    price: Optional[float]
    booking_url: str


class BookingState(TypedDict):
    session_id: str
    trip_id: int
    requirements: Dict[str, Any]
    flight_results: Annotated[List[BookingResult], operator.add]
    train_results: Annotated[List[BookingResult], operator.add]
    hotel_results: Annotated[List[BookingResult], operator.add]
    is_complete: bool
