from typing import List
from langgraph.graph import StateGraph, END, START
from langgraph.types import Send
from agents.booking.state import BookingState
from agents.booking.flight.agent import search_flights
from agents.booking.train.agent import search_trains
from agents.booking.hotel.agent import search_hotels


def fork_booking_search(state: BookingState) -> List[Send]:
    return [
        Send("search_flights", state),
        Send("search_trains", state),
        Send("search_hotels", state),
    ]


def collect_booking_results(state: BookingState) -> dict:
    return {"is_complete": True}


def build_booking_graph():
    graph = StateGraph(BookingState)
    graph.add_node("search_flights", search_flights)
    graph.add_node("search_trains", search_trains)
    graph.add_node("search_hotels", search_hotels)
    graph.add_node("collect_results", collect_booking_results)

    graph.add_conditional_edges(
        START,
        fork_booking_search,
        ["search_flights", "search_trains", "search_hotels"],
    )
    graph.add_edge("search_flights", "collect_results")
    graph.add_edge("search_trains", "collect_results")
    graph.add_edge("search_hotels", "collect_results")
    graph.add_edge("collect_results", END)
    return graph.compile()


booking_graph = build_booking_graph()
