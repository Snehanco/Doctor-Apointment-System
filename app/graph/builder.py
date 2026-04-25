from langgraph.graph import START, END, StateGraph
from app.graph.state import AppointmentState


def supervisor_node(state: AppointmentState) -> dict:
    return {
        "route": "info",
        "response": f"Supervisor received: {state['user_message']}",
    }


def build_graph():
    graph = StateGraph(AppointmentState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", END)
    return graph.compile()
