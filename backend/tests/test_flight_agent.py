from unittest.mock import patch, AsyncMock
from agents.booking.state import BookingState
from agents.booking.flight.agent import search_flights


def _make_state() -> BookingState:
    return BookingState(
        session_id="test-session",
        trip_id=1,
        requirements={
            "origin": "北京",
            "destination": "上海",
            "depart_date": "2026-05-01",
        },
        flight_results=[],
        train_results=[],
        hotel_results=[],
        is_complete=False,
    )


def test_search_flights_returns_results():
    mock_results = [
        {"title": "北京-上海特价机票", "snippet": "最低299元", "link": "https://example.com/1"},
        {"title": "首都机场出发", "snippet": "多班次可选", "link": "https://example.com/2"},
    ]
    with patch("agents.booking.flight.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=mock_results)
        result = search_flights(_make_state())

    assert len(result["flight_results"]) >= 1
    assert result["flight_results"][0]["type"] == "flight"
    assert result["flight_results"][0]["booking_url"] != ""


def test_search_flights_empty_key_returns_placeholder():
    with patch("agents.booking.flight.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=[])
        result = search_flights(_make_state())

    assert len(result["flight_results"]) >= 1
    assert result["flight_results"][0]["type"] == "flight"
    assert "qunar.com" in result["flight_results"][0]["booking_url"]
