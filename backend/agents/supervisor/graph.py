from langgraph.graph import StateGraph, END
from agents.supervisor.state import SupervisorState
from agents.info_collection.graph import info_collection_graph
from agents.info_collection.state import InfoCollectionState
from agents.booking.graph import booking_graph
from agents.booking.state import BookingState


def run_info_collection(state: SupervisorState) -> dict:
    req = state["requirements"]
    sub_state = InfoCollectionState(
        session_id=state["session_id"],
        destination=req.get("destination", ""),
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )
    info_collection_graph.invoke(sub_state)
    return {"info_collection_done": True}


def run_booking(state: SupervisorState) -> dict:
    req = state.get("requirements", {})
    sub_state = BookingState(
        session_id=state["session_id"],
        trip_id=state.get("trip_id") or 0,
        requirements=req,
        flight_results=[],
        train_results=[],
        hotel_results=[],
        is_complete=False,
    )
    booking_graph.invoke(sub_state)
    return {"booking_done": True}


def build_supervisor_graph():
    graph = StateGraph(SupervisorState)
    graph.add_node("info_collection", run_info_collection)
    graph.add_node("booking", run_booking)
    graph.set_entry_point("info_collection")
    graph.add_edge("info_collection", "booking")
    graph.add_edge("booking", END)
    return graph.compile()


supervisor_graph = build_supervisor_graph()
