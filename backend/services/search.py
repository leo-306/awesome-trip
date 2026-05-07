import httpx
from typing import Optional, List, Dict
from config.settings import get_settings

settings = get_settings()


class SearchService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key if api_key is not None else settings.serper_api_key
        self.url = "https://google.serper.dev/search"

    async def search(self, query: str, num: int = 10) -> List[Dict]:
        if not self.api_key:
            return []
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                self.url,
                headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                json={"q": query, "num": num, "gl": "cn", "hl": "zh-cn"},
            )
            resp.raise_for_status()
            data = resp.json()
            return [
                {"title": r.get("title", ""), "snippet": r.get("snippet", ""), "link": r.get("link", "")}
                for r in data.get("organic", [])
            ]
