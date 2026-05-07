import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from agents.info_collection.graph import build_info_collection_graph
from agents.info_collection.state import InfoCollectionState


def make_initial_state() -> InfoCollectionState:
    return InfoCollectionState(
        session_id="sess-graph-test",
        destination="大理",
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )


@patch("agents.info_collection.content.agent.ChatAnthropic")
@patch("agents.info_collection.content.agent.scratchpad")
@patch("agents.info_collection.content.fork_agent.search_service")
@patch("agents.info_collection.content.fork_agent.scratchpad")
@patch("agents.info_collection.location.agent.scratchpad")
@patch("agents.info_collection.location.fork_agent.amap_service")
@patch("agents.info_collection.location.fork_agent.scratchpad")
def test_graph_runs_end_to_end(
    mock_loc_sp, mock_amap, mock_loc_init_sp,
    mock_content_fork_sp, mock_search, mock_content_sp, mock_llm_class
):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='["大理古城", "洱海"]')
    mock_search.search = AsyncMock(return_value=[
        {"title": "大理攻略", "snippet": "大理古城值得一游", "link": "http://example.com"}
    ])
    mock_amap.search_poi = AsyncMock(return_value=[
        {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "景点", "rating": "4.8"}
    ])

    graph = build_info_collection_graph()
    result = graph.invoke(make_initial_state())

    assert result["is_complete"] is True
    assert "大理古城" in result["zones"]
