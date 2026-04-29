import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from services.search import SearchService


@pytest.mark.asyncio
async def test_search_returns_results():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "organic": [
            {"title": "大理旅游攻略", "snippet": "大理古城是云南的著名景点", "link": "http://example.com/1"},
            {"title": "洱海骑行", "snippet": "环洱海骑行路线推荐", "link": "http://example.com/2"},
        ]
    }
    mock_response.raise_for_status = MagicMock()
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_response):
        service = SearchService(api_key="test-key")
        results = await service.search("大理旅游攻略")
    assert len(results) == 2
    assert results[0]["title"] == "大理旅游攻略"


@pytest.mark.asyncio
async def test_search_empty_key_returns_empty():
    service = SearchService(api_key="")
    results = await service.search("大理")
    assert results == []
