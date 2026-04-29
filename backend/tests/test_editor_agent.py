from unittest.mock import patch, MagicMock
from agents.editor.nodes import edit_itinerary_node
from agents.editor.state import EditorState

CURRENT_ITINERARY = [
    {"day": 1, "date": "2026-05-01",
     "waypoints": [{"name": "大理古城", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
     "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"}}
]

MOCK_RESPONSE = '''{
  "updated_days": [{"day": 1, "date": "2026-05-01",
    "waypoints": [{"name": "苍山", "lng": 100.103, "lat": 25.702, "type": "attraction"}],
    "schedule": {"morning": "游览古城", "afternoon": "苍山索道", "evening": "洋人街晚餐"}}],
  "a2ui_updates": [{"id": "day-1", "type": "ItineraryCard", "props": {"day": 1}}]
}'''


@patch("agents.editor.nodes.ChatAnthropic")
def test_edit_updates_correct_day(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_RESPONSE)
    state = EditorState(
        session_id="sess-edit", trip_id=1,
        user_instruction="把第1天下午改成去苍山索道",
        current_itinerary=CURRENT_ITINERARY,
        updated_days=[], a2ui_updates=[], is_complete=False,
    )
    result = edit_itinerary_node(state)
    assert result["is_complete"] is True
    assert len(result["updated_days"]) == 1
    assert result["updated_days"][0]["schedule"]["afternoon"] == "苍山索道"
    assert len(result["a2ui_updates"]) == 1


@patch("agents.editor.nodes.ChatAnthropic")
def test_edit_invalid_json_returns_empty(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="invalid")
    state = EditorState(
        session_id="sess-edit-2", trip_id=1,
        user_instruction="修改行程", current_itinerary=[],
        updated_days=[], a2ui_updates=[], is_complete=False,
    )
    result = edit_itinerary_node(state)
    assert result["updated_days"] == []
    assert result["a2ui_updates"] == []
