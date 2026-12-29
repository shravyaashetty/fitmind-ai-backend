from langchain_core.messages import HumanMessage

from app.core.database import SessionLocal
from app.graph.builder import fitness_graph
from app.graph.state import FitnessState
from app.services.ai_coach_context import load_ai_coach_context


async def run_ai_coach(
    user_id: int,
    thread_id: str,
    latest_user_message: str,
) -> dict:
    """Load persisted context and run the AI Coach graph for one turn."""

    db = SessionLocal()
    try:
        state = load_ai_coach_context(user_id, db)
    finally:
        db.close()

    state.thread_id = thread_id
    state.messages.append(HumanMessage(content=latest_user_message))

    result = await fitness_graph.ainvoke(
        state.model_dump(mode="python"),
        config={"configurable": {"thread_id": thread_id}},
    )

    return {
        "final_response": result.get("final_response"),
        "workout_result": result.get("workout_result", {}),
        "nutrition_result": result.get("nutrition_result", {}),
        "micronutrient_result": result.get("micronutrient_result", {}),
    }
