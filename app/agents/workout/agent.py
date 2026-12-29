import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.graph.state import FitnessState


WORKOUT_SYSTEM_PROMPT = """
You are the Workout Agent for FitMind AI.
Create a practical, personalized workout plan using the supplied request,
profile and fitness goals. Respect stated limitations and allergies. Do not
invent missing health information or present medical guidance as diagnosis.

Return concise structured text with:
- plan_summary
- weekly_schedule
- exercises
- progression
- safety_notes
"""


def get_latest_user_request(state: FitnessState) -> str:
    for message in reversed(state.messages):
        if isinstance(message, HumanMessage):
            content = message.content
            if isinstance(content, str) and content.strip():
                return content.strip()

    raise ValueError("No valid user message found in FitnessState.")


async def workout_agent(state: FitnessState) -> dict:
    """Generate a personalized workout plan and update workout_result."""

    user_request = get_latest_user_request(state)
    context = {
        "user_request": user_request,
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "wearable_data": state.wearable_data,
        "confirmed_observations": state.confirmed_observations,
    }

    response = await get_llm().ainvoke(
        [
            SystemMessage(content=WORKOUT_SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(context, default=str)),
        ]
    )

    return {
        "workout_result": {
            "status": "completed",
            "plan": str(response.content),
        }
    }
