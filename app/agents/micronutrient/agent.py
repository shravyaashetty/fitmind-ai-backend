import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.workout.agent import (
    get_latest_user_request,
    get_recent_conversation,
)
from app.core.llm import get_llm
from app.graph.state import FitnessState


MICRONUTRIENT_SYSTEM_PROMPT = """
You are the Micronutrient Agent for FitMind AI.
Analyse the supplied dietary preferences, nutrition-related context and
confirmed health observations to identify potential nutrient gaps.

Use only confirmed observations and supplied information. Do not diagnose
nutrient deficiencies or medical conditions. Do not prescribe supplements,
medication or specific therapeutic doses.

Use recent conversation context and previous micronutrient and nutrition
results to resolve follow-up references such as "that plan", "replace this"
and "explain more". Address the requested change or explanation without
repeating unrelated analysis. Ask a concise clarification question if the
reference cannot be resolved safely.

Return concise structured text with:
- assessment_summary
- potential_gaps
- food_sources
- dietary_considerations
- observations_requiring_clinical_review
- safety_notes
"""


async def micronutrient_agent(state: FitnessState) -> dict:
    """Assess potential nutrient gaps and update micronutrient_result."""

    user_request = get_latest_user_request(state)
    context = {
        "user_request": user_request,
        "recent_conversation": get_recent_conversation(state),
        "previous_micronutrient_result": state.micronutrient_result or None,
        "previous_nutrition_result": state.nutrition_result or None,
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "dietary_preferences": state.dietary_preferences,
        "allergies": state.allergies,
        "lab_results": state.lab_results,
        "confirmed_observations": state.confirmed_observations,
    }

    response = await get_llm().ainvoke(
        [
            SystemMessage(content=MICRONUTRIENT_SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(context, default=str)),
        ]
    )

    return {
        "micronutrient_result": {
            "status": "completed",
            "assessment": str(response.content),
        }
    }
