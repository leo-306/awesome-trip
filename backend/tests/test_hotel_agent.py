from unittest.mock import patch, AsyncMock
from agents.booking.state import BookingState
from agents.booking.hotel.agent import search_hotels


def _make_state() -> BookingState:
    return BookingState(
        session_id="test-session",
        trip_id=1,
        requirements={
            "origin": "北京",
            "destination": "上海",
            "depart_date": "2026-05-01",
            "return_date": "2026-05-05",
            "budget": "500",
        },
        flight_results=[],
        train_results=[],
        hotel_results=[],
        is_complete=False,
    )


def test_search_hotels_returns_results():
    mock_results = [
        {"title": "上海外滩如家酒店", "snippet": "价格199/晚", "link": "https://hotels.ctrip.com/hotel/1"},
        {"title": "上海豫园精品民宿", "snippet": "特惠套餐", "link": "https://hotels.ctrip.com/hotel/2"},
    ]
    with patch("agents.booking.hotel.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=mock_results)
        result = search_hotels(_make_state())

    assert len(result["hotel_results"]) >= 1
    assert result["hotel_results"][0]["type"] == "hotel"


def test_search_hotels_provides_ctrip_fallback():
    with patch("agents.booking.hotel.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=[])
        result = search_hotels(_make_state())

    assert len(result["hotel_results"]) >= 1
    url = result["hotel_results"][0]["booking_url"]
    assert "ctrip.com" in url or "fliggy.com" in url
