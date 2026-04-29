from langgraph.graph import StateGraph, END
from agents.clarification.state import ClarificationState
from agents.clarification.nodes import generate_form_node


def build_clarification_graph():
    graph = StateGraph(ClarificationState)
    graph.add_node("generate_form", generate_form_node)
    graph.set_entry_point("generate_form")
    graph.add_edge("generate_form", END)
    return graph.compile()


clarification_graph = build_clarification_graph()
