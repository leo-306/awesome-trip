from langgraph.graph import StateGraph, END
from agents.editor.state import EditorState
from agents.editor.nodes import edit_itinerary_node


def build_editor_graph():
    graph = StateGraph(EditorState)
    graph.add_node("edit_itinerary", edit_itinerary_node)
    graph.set_entry_point("edit_itinerary")
    graph.add_edge("edit_itinerary", END)
    return graph.compile()


editor_graph = build_editor_graph()
