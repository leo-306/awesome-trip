import asyncio
from typing import Dict
from agents.info_collection.state import ZoneSearchInput
from agents.scratchpad.manager import scratchpad
from services.search import SearchService

search_service = SearchService()


def content_fork_node(input: ZoneSearchInput) -> Dict:
    """片区子 Agent：搜索单个片区的内容，写入 scratchpad"""
    zone = input["zone_name"]
    destination = input["destination"]
    session_id = input["session_id"]

    queries = [
        f"{destination} {zone} 旅游攻略",
        f"{destination} {zone} 景点推荐",
        f"{destination} {zone} 美食推荐",
    ]

    all_results = []
    loop = asyncio.new_event_loop()
    try:
        for query in queries:
            results = loop.run_until_complete(search_service.search(query, num=5))
            all_results.extend(results)
    finally:
        loop.close()

    summary_lines = [f"\n### {zone}"]
    for r in all_results[:6]:
        summary_lines.append(f"- [{r['title']}]({r['link']}): {r['snippet'][:80]}")

    scratchpad.append(session_id, "content_agent", "\n".join(summary_lines) + "\n")

    return {"content_results": [{"zone_name": zone, "results": all_results}]}
