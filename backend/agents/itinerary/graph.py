from langgraph.graph import StateGraph, END
from agents.itinerary.state import ItineraryState
from agents.itinerary.nodes import generate_itinerary_node


def build_itinerary_graph():
    graph = StateGraph(ItineraryState)
    graph.add_node("generate_itinerary", generate_itinerary_node)
    graph.set_entry_point("generate_itinerary")
    graph.add_edge("generate_itinerary", END)
    return graph.compile()


itinerary_graph = build_itinerary_graph()
