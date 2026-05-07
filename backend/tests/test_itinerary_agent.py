from unittest.mock import patch, MagicMock
from agents.itinerary.nodes import generate_itinerary_node
from agents.itinerary.state import ItineraryState

MOCK_ITINERARY = '''[
  {
    "day": 1, "date": "2026-05-01",
    "waypoints": [{"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
    "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"},
    "meals": {"breakfast": "客栈早餐", "lunch": "古城米线", "dinner": "洋人街烧烤"},
    "accommodation": "大理古城客栈",
    "tips": "古城内步行即可"
  }
]'''


def make_state() -> ItineraryState:
    return ItineraryState(
        session_id="sess-itin-test", trip_id=1,
        requirements={"origin": "北京", "destination": "大理", "depart_date": "2026-05-01",
                       "return_date": "2026-05-03", "people_count": 2},
        content_summary="", location_summary="",
        user_memories=["[preference] 偏好文化类景点"],
        itinerary_days=[], is_complete=False,
    )


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_generate_itinerary_returns_days(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = "## 已收集\n- 大理古城"
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_ITINERARY)
    result = generate_itinerary_node(make_state())
    assert result["is_complete"] is True
    assert len(result["itinerary_days"]) == 1


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_waypoints_in_output(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = ""
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_ITINERARY)
    result = generate_itinerary_node(make_state())
    wp = result["itinerary_days"][0]["waypoints"][0]
    assert "lng" in wp and "lat" in wp
    assert wp["lng"] == 100.158


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_invalid_json_returns_empty(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = ""
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="这是无效的 JSON 输出")
    result = generate_itinerary_node(make_state())
    assert result["is_complete"] is False
    assert result["itinerary_days"] == []
