from unittest.mock import patch, AsyncMock
from agents.booking.graph import booking_graph
from agents.booking.state import BookingState


def test_booking_graph_runs_all_agents():
    mock_flight = [{"title": "Flight", "snippet": "test", "link": "https://example.com/f"}]
    mock_train = [{"title": "Train", "snippet": "test", "link": "https://www.12306.cn/t"}]
    mock_hotel = [{"title": "Hotel", "snippet": "test", "link": "https://hotels.ctrip.com/h"}]

    with patch("agents.booking.flight.agent.SearchService") as MockFlight, \
         patch("agents.booking.train.agent.SearchService") as MockTrain, \
         patch("agents.booking.hotel.agent.SearchService") as MockHotel:

        MockFlight.return_value.search = AsyncMock(return_value=mock_flight)
        MockTrain.return_value.search = AsyncMock(return_value=mock_train)
        MockHotel.return_value.search = AsyncMock(return_value=mock_hotel)

        initial_state = BookingState(
            session_id="test",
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
        result = booking_graph.invoke(initial_state)

    assert result["is_complete"] is True
    assert len(result["flight_results"]) >= 1
    assert len(result["train_results"]) >= 1
    assert len(result["hotel_results"]) >= 1
