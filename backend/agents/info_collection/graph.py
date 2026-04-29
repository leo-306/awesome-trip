from langgraph.graph import StateGraph, END
from agents.info_collection.state import InfoCollectionState
from agents.info_collection.content.agent import detect_zones_node, fork_content_search, collect_content_results
from agents.info_collection.content.fork_agent import content_fork_node
from agents.info_collection.location.agent import init_location_scratchpad, fork_location_search
from agents.info_collection.location.fork_agent import location_fork_node


def build_info_collection_graph():
    graph = StateGraph(InfoCollectionState)

    graph.add_node("detect_zones", detect_zones_node)
    graph.add_node("content_fork", content_fork_node)
    graph.add_node("init_location", init_location_scratchpad)
    graph.add_node("location_fork", location_fork_node)
    graph.add_node("collect_results", collect_content_results)

    graph.set_entry_point("detect_zones")
    graph.add_conditional_edges("detect_zones", fork_content_search, ["content_fork"])
    graph.add_edge("content_fork", "init_location")
    graph.add_conditional_edges("init_location", fork_location_search, ["location_fork"])
    graph.add_edge("location_fork", "collect_results")
    graph.add_edge("collect_results", END)

    return graph.compile()


info_collection_graph = build_info_collection_graph()
