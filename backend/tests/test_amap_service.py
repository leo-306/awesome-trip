import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from services.amap import AmapService


@pytest.mark.asyncio
async def test_search_poi_returns_results():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "status": "1",
        "pois": [
            {"name": "大理古城", "location": "100.158,25.689", "type": "旅游景点",
             "biz_ext": {"rating": "4.8"}, "address": "大理市"},
        ],
    }
    mock_response.raise_for_status = MagicMock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_response):
        service = AmapService(api_key="test-key")
        results = await service.search_poi("大理古城", city="大理")
    assert len(results) == 1
    assert results[0]["name"] == "大理古城"
    assert results[0]["lng"] == 100.158
    assert results[0]["lat"] == 25.689


@pytest.mark.asyncio
async def test_search_poi_empty_key_returns_empty():
    service = AmapService(api_key="")
    results = await service.search_poi("大理")
    assert results == []
