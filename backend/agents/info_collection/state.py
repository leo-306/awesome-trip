from typing import TypedDict, Annotated, List
import operator


class ZoneSearchInput(TypedDict):
    session_id: str
    zone_name: str
    destination: str
    search_type: str


class ZoneSearchResult(TypedDict):
    zone_name: str
    results: List[dict]


class InfoCollectionState(TypedDict):
    session_id: str
    destination: str
    zones: List[str]
    content_results: Annotated[List[ZoneSearchResult], operator.add]
    location_results: Annotated[List[ZoneSearchResult], operator.add]
    is_complete: bool
