import asyncio
import urllib.parse
from typing import List, Dict, Any
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService


def search_trains(state: BookingState) -> Dict[str, Any]:
    req = state["requirements"]
    origin = req.get("origin", "")
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")

    search_service = SearchService()
    query = f"{origin} {destination} 高铁 火车 {depart_date} 时刻表 余票"
    loop = asyncio.new_event_loop()
    try:
        results = loop.run_until_complete(search_service.search(query, num=5))
    finally:
        loop.close()

    train_results: List[BookingResult] = []
    for r in results[:3]:
        train_results.append(BookingResult(
            type="train",
            provider="12306",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"] if "12306" in r["link"] else "https://www.12306.cn",
        ))

    if not train_results:
        train_results.append(BookingResult(
            type="train",
            provider="12306",
            detail={"note": "请前往 12306 查询火车票"},
            price=None,
            booking_url=(
                f"https://www.12306.cn/index/pages/tickets/tickets.html"
                f"?fs={urllib.parse.quote(origin)}"
                f"&ts={urllib.parse.quote(destination)}"
                f"&date={depart_date}"
            ),
        ))

    return {"train_results": train_results}
