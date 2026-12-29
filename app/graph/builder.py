from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

from app.agents.micronutrient.agent import micronutrient_agent
from app.agents.nutrition.agent import nutrition_agent
from app.agents.supervisor.agent import supervisor_agent
from app.agents.workout.agent import workout_agent
from app.graph.state import FitnessState


def route_selected_agents(state: FitnessState) -> list[str]:
    """Route to every specialist selected by the Supervisor."""

    selected = set(state.selected_agents)
    routes = [
        agent
        for agent in ("workout", "nutrition", "micronutrient")
        if agent in selected
    ]
    return routes or [END]


def coordinator(state: FitnessState) -> dict:
    """Temporarily combine specialist results until the real Coordinator exists."""

    return {
        "combined_result": {
            "workout": state.workout_result,
            "nutrition": state.nutrition_result,
            "micronutrient": state.micronutrient_result,
        }
    }


builder = StateGraph(FitnessState)
builder.add_node("Supervisor", supervisor_agent)
builder.add_node("workout", workout_agent)
builder.add_node("nutrition", nutrition_agent)
builder.add_node("micronutrient", micronutrient_agent)
builder.add_node("Coordinator", coordinator)

builder.add_edge(START, "Supervisor")
builder.add_conditional_edges("Supervisor", route_selected_agents)
builder.add_edge("workout", "Coordinator")
builder.add_edge("nutrition", "Coordinator")
builder.add_edge("micronutrient", "Coordinator")
builder.add_edge("Coordinator", END)

fitness_graph = builder.compile(checkpointer=InMemorySaver())
