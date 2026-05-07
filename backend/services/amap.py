import httpx
from typing import Optional, List, Dict
from config.settings import get_settings

settings = get_settings()


class AmapService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key if api_key is not None else settings.amap_api_key
        self.base_url = "https://restapi.amap.com/v3"

    async def search_poi(self, keywords: str, city: str = "", poi_type: str = "") -> List[Dict]:
        if not self.api_key:
            return []
        params = {
            "key": self.api_key, "keywords": keywords, "city": city,
            "types": poi_type, "output": "json", "offset": 20, "extensions": "all",
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{self.base_url}/place/text", params=params)
            resp.raise_for_status()
            data = resp.json()
        if data.get("status") != "1":
            return []
        results = []
        for poi in data.get("pois", []):
            loc = poi.get("location", "").split(",")
            if len(loc) != 2:
                continue
            results.append({
                "name": poi.get("name", ""),
                "lng": float(loc[0]),
                "lat": float(loc[1]),
                "type": poi.get("type", ""),
                "rating": poi.get("biz_ext", {}).get("rating", ""),
                "address": poi.get("address", ""),
            })
        return results
