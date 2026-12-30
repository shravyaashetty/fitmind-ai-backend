import json

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

from app.core.llm import get_llm
from app.agents.micronutrient.agent import micronutrient_agent
from app.agents.nutrition.agent import nutrition_agent
from app.agents.supervisor.agent import supervisor_agent
from app.agents.workout.agent import workout_agent
from app.graph.state import FitnessState


def route_selected_agents(state: FitnessState) -> list[str]:
    """Route to every specialist selected by the Supervisor."""

    if state.requires_clarification and not state.selected_agents:
        return ["Coordinator"]

    selected = set(state.selected_agents)
    routes = [
        agent
        for agent in ("workout", "nutrition", "micronutrient")
        if agent in selected
    ]
    return routes or [END]


async def coordinator(state: FitnessState) -> dict:
    """Synthesize selected specialist results into a user-facing response."""

    if state.requires_clarification:
        return {"final_response": state.clarification_question}

    specialist_results = {
        "workout": state.workout_result,
        "nutrition": state.nutrition_result,
        "micronutrient": state.micronutrient_result,
    }
    selected_results = {
        name: result
        for name, result in specialist_results.items()
        if name in state.selected_agents and result
    }

    if not selected_results:
        return {
            "combined_result": {},
            "final_response": (
                "I couldn't prepare a specialist response for this request. "
                "Please try again or provide more detail."
            ),
        }

    latest_user_request = next(
        (
            message.content
            for message in reversed(state.messages)
            if isinstance(message, HumanMessage)
            and isinstance(message.content, str)
            and message.content.strip()
        ),
        "",
    )

    response = await get_llm().ainvoke(
        [
            SystemMessage(
                content=(
                    "You are the FitMind AI Coordinator. Synthesize the "
                    "provided specialist results into one clear, coherent "
                    "response that directly addresses the user's request. "
                    "Use only the supplied results, preserve their safety "
                    "caveats, avoid contradictions and repetition, and do "
                    "not invent recommendations. Return only the response "
                    "text intended for the user."
                )
            ),
            HumanMessage(
                content=json.dumps(
                    {
                        "user_request": latest_user_request,
                        "specialist_results": selected_results,
                    },
                    default=str,
                )
            ),
        ]
    )
    final_response = str(response.content).strip()

    if not final_response:
        final_response = (
            "Your specialist results are ready, but I couldn't combine them "
            "into a response. Please try again."
        )

    return {
        "combined_result": selected_results,
        "final_response": final_response,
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
