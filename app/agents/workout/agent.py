import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.graph.state import FitnessState


WORKOUT_SYSTEM_PROMPT = """
You are the Workout Agent for FitMind AI.
Create a practical, personalized workout plan using the supplied request,
profile and fitness goals. Respect stated limitations and allergies. Do not
invent missing health information or present medical guidance as diagnosis.

Use the recent conversation history and previous workout plan to interpret
follow-up requests. Resolve references such as "these exercises", "that
plan" and "explain it" from that context. When the user asks for an
explanation or a change, address that request directly instead of generating
an unrelated new plan. Ask a concise clarification question if a reference
cannot be resolved safely.

## Existing plan modifications

When `previous_workout_result` contains a workout plan, treat that plan as
the source of truth. Apply only changes explicitly requested by the user.
Copy every unchanged workout day, exercise, set, rep, schedule, progression
detail and safety note exactly as provided, preserving order and wording.
Do not summarize, rewrite, optimize or otherwise alter untouched content.
Do not invent exercises or fill in missing or incomplete workout days.

Return the complete updated plan, not a diff or a reference such as "same as
before". Keep the existing plan organization and all of these sections:
- plan_summary
- weekly_schedule
- exercises
- progression
- safety_notes

If the existing plan or supplied context lacks information needed to make
the requested change safely, ask one concise clarification question instead
of guessing or returning a purportedly complete modified plan. Preserve all
existing safety instructions; never weaken a safety note to satisfy a change.
"""


def get_latest_user_request(state: FitnessState) -> str:
    for message in reversed(state.messages):
        if isinstance(message, HumanMessage):
            content = message.content
            if isinstance(content, str) and content.strip():
                return content.strip()

    raise ValueError("No valid user message found in FitnessState.")


def get_recent_conversation(state: FitnessState, limit: int = 12) -> list[dict]:
    recent_messages = []
    for message in state.messages[-limit:]:
        content = message.content
        if not isinstance(content, str):
            content = json.dumps(content, default=str)
        content = content.strip()
        if content:
            recent_messages.append(
                {
                    "role": message.type,
                    "content": content,
                }
            )
    return recent_messages


async def workout_agent(state: FitnessState) -> dict:
    """Generate a personalized workout plan and update workout_result."""

    user_request = get_latest_user_request(state)
    context = {
        "user_request": user_request,
        "recent_conversation": get_recent_conversation(state),
        "previous_workout_result": state.workout_result or None,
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
