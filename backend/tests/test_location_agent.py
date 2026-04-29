import pytest
from unittest.mock import patch, AsyncMock
from agents.info_collection.location.fork_agent import location_fork_node
from agents.info_collection.state import ZoneSearchInput


def make_input(zone: str) -> ZoneSearchInput:
    return ZoneSearchInput(
        session_id="sess-loc-test",
        zone_name=zone,
        destination="大理",
        search_type="location",
    )


@patch("agents.info_collection.location.fork_agent.amap_service")
@patch("agents.info_collection.location.fork_agent.scratchpad")
def test_location_fork_writes_scratchpad(mock_sp, mock_amap):
    mock_amap.search_poi = AsyncMock(return_value=[
        {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "旅游景点", "rating": "4.8"}
    ])

    result = location_fork_node(make_input("大理古城"))

    assert result["location_results"][0]["zone_name"] == "大理古城"
    assert len(result["location_results"][0]["results"]) == 1
    mock_sp.append.assert_called_once()
