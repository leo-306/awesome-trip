import pytest
from unittest.mock import patch, MagicMock
from agents.info_collection.content.agent import detect_zones_node
from agents.info_collection.state import InfoCollectionState


def make_state(destination: str) -> InfoCollectionState:
    return InfoCollectionState(
        session_id="sess-test",
        destination=destination,
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )


@patch("agents.info_collection.content.agent.ChatAnthropic")
def test_detect_zones_returns_list(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='["大理古城", "洱海", "苍山"]')

    with patch("agents.info_collection.content.agent.scratchpad"):
        state = make_state("大理")
        result = detect_zones_node(state)

    assert result["zones"] == ["大理古城", "洱海", "苍山"]


@patch("agents.info_collection.content.agent.ChatAnthropic")
def test_detect_zones_fallback_on_invalid_json(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="invalid json")

    with patch("agents.info_collection.content.agent.scratchpad"):
        state = make_state("大理")
        result = detect_zones_node(state)

    assert result["zones"] == ["大理"]
