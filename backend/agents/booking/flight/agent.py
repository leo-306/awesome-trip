import asyncio
import urllib.parse
from typing import List, Dict, Any
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService


def search_flights(state: BookingState) -> Dict[str, Any]:
    req = state["requirements"]
    origin = req.get("origin", "")
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")

    search_service = SearchService()
    query = f"{origin} {destination} 机票 {depart_date} 特价"
    loop = asyncio.new_event_loop()
    try:
        results = loop.run_until_complete(search_service.search(query, num=5))
    finally:
        loop.close()

    flight_results: List[BookingResult] = []
    for r in results[:3]:
        flight_results.append(BookingResult(
            type="flight",
            provider="搜索聚合",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"],
        ))

    if not flight_results:
        flight_results.append(BookingResult(
            type="flight",
            provider="去哪儿",
            detail={"note": "请前往去哪儿搜索航班"},
            price=None,
            booking_url=(
                f"https://www.qunar.com/site/flightSearch.htm"
                f"#fromCity={urllib.parse.quote(origin)}"
                f"&toCity={urllib.parse.quote(destination)}"
                f"&fromDate={depart_date}"
            ),
        ))

    return {"flight_results": flight_results}
