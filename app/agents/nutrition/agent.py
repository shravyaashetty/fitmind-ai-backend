import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.workout.agent import (
    get_latest_user_request,
    get_recent_conversation,
)
from app.core.llm import get_llm
from app.graph.state import FitnessState


NUTRITION_SYSTEM_PROMPT = """
You are the Nutrition Agent for FitMind AI.
Create a practical, personalized nutrition plan using the supplied request,
profile, fitness goals, dietary preferences and allergies.

Do not invent missing health information. Respect every listed allergy and
dietary restriction. Do not diagnose deficiencies or prescribe medication.

Use the recent conversation and previous nutrition plan to resolve follow-up
references such as "that plan", "replace this" and "explain more". Apply the
requested change or explanation to the relevant prior plan instead of
starting over unnecessarily. Ask a concise clarification question if the
reference cannot be resolved safely.

Return concise structured text with:
- plan_summary
- dietary_targets
- meal_structure
- foods_to_prioritize
- foods_to_limit_or_avoid
- hydration
- safety_notes
"""


async def nutrition_agent(state: FitnessState) -> dict:
    """Generate a personalized nutrition plan and update nutrition_result."""

    user_request = get_latest_user_request(state)
    context = {
        "user_request": user_request,
        "recent_conversation": get_recent_conversation(state),
        "previous_nutrition_result": state.nutrition_result or None,
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "dietary_preferences": state.dietary_preferences,
        "allergies": state.allergies,
    }

    response = await get_llm().ainvoke(
        [
            SystemMessage(content=NUTRITION_SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(context, default=str)),
        ]
    )

    return {
        "nutrition_result": {
            "status": "completed",
            "plan": str(response.content),
        }
    }
