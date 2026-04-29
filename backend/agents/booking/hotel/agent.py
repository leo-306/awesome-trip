import asyncio
import urllib.parse
from typing import List, Dict, Any
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService


def search_hotels(state: BookingState) -> Dict[str, Any]:
    req = state["requirements"]
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")
    return_date = req.get("return_date", "")
    budget = req.get("budget", "")

    search_service = SearchService()
    query = f"{destination} 酒店 民宿 推荐 {depart_date} 预算{budget}"
    loop = asyncio.new_event_loop()
    try:
        results = loop.run_until_complete(search_service.search(query, num=6))
    finally:
        loop.close()

    hotel_results: List[BookingResult] = []
    for r in results[:4]:
        hotel_results.append(BookingResult(
            type="hotel",
            provider="搜索聚合",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"],
        ))

    if not hotel_results:
        encoded_dest = urllib.parse.quote(destination)
        hotel_results.append(BookingResult(
            type="hotel",
            provider="携程",
            detail={"note": "请前往携程搜索酒店"},
            price=None,
            booking_url=(
                f"https://hotels.ctrip.com/domestic/listing.html"
                f"?city={encoded_dest}"
                f"&checkin={depart_date}"
                f"&checkout={return_date}"
            ),
        ))

    return {"hotel_results": hotel_results}
