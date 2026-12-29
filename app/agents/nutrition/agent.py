import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.graph.state import FitnessState


NUTRITION_SYSTEM_PROMPT = """
You are the Nutrition Agent for FitMind AI.
Create a practical, personalized nutrition plan using the supplied request,
profile, fitness goals, dietary preferences and allergies.

Do not invent missing health information. Respect every listed allergy and
dietary restriction. Do not diagnose deficiencies or prescribe medication.

Return concise structured text with:
- plan_summary
- dietary_targets
- meal_structure
- foods_to_prioritize
- foods_to_limit_or_avoid
- hydration
- safety_notes
"""


def get_latest_user_request(state: FitnessState) -> str:
    for message in reversed(state.messages):
        if isinstance(message, HumanMessage):
            content = message.content
            if isinstance(content, str) and content.strip():
                return content.strip()

    raise ValueError("No valid user message found in FitnessState.")


async def nutrition_agent(state: FitnessState) -> dict:
    """Generate a personalized nutrition plan and update nutrition_result."""

    user_request = get_latest_user_request(state)
    context = {
        "user_request": user_request,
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
