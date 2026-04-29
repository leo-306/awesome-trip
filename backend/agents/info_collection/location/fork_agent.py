import asyncio
from typing import Dict
from agents.info_collection.state import ZoneSearchInput
from agents.scratchpad.manager import scratchpad
from services.amap import AmapService

amap_service = AmapService()


def location_fork_node(input: ZoneSearchInput) -> Dict:
    zone = input["zone_name"]
    session_id = input["session_id"]
    city = input["destination"]

    loop = asyncio.new_event_loop()
    try:
        pois = loop.run_until_complete(amap_service.search_poi(zone, city=city))
    finally:
        loop.close()

    summary_lines = [f"\n### {zone} POI"]
    for poi in pois[:8]:
        summary_lines.append(
            f"- {poi['name']} ({poi['type']}) [{poi['lng']},{poi['lat']}] 评分:{poi.get('rating', 'N/A')}"
        )

    scratchpad.append(session_id, "location_agent", "\n".join(summary_lines) + "\n")

    return {"location_results": [{"zone_name": zone, "results": pois}]}
