from unittest.mock import patch, AsyncMock
from agents.booking.state import BookingState
from agents.booking.train.agent import search_trains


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


def test_search_trains_returns_results():
    mock_results = [
        {"title": "G1 北京南-上海虹桥", "snippet": "历时4h28m", "link": "https://www.12306.cn/ticket/1"},
    ]
    with patch("agents.booking.train.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=mock_results)
        result = search_trains(_make_state())

    assert len(result["train_results"]) >= 1
    assert result["train_results"][0]["type"] == "train"


def test_search_trains_provides_12306_fallback():
    with patch("agents.booking.train.agent.SearchService") as MockService:
        instance = MockService.return_value
        instance.search = AsyncMock(return_value=[])
        result = search_trains(_make_state())

    assert len(result["train_results"]) >= 1
    assert "12306" in result["train_results"][0]["booking_url"]
