
import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.supervisor.prompts import SUPERVISOR_SYSTEM_PROMPT
from app.agents.supervisor.schemas import (
    AgentName,
    SupervisorDecision,
)
from app.core.llm import get_llm
from app.graph.state import FitnessState


logger = logging.getLogger(__name__)
_SECRET_MARKER_PATTERN = re.compile(
    r"\b(?:password|passphrase|token|api[\s_-]?key|secret|credential|authorization|bearer)\b",
    re.IGNORECASE,
)
_SECRET_VALUE_PATTERN = re.compile(
    r"\b(?:gsk_[A-Za-z0-9_-]{12,}|sk-[A-Za-z0-9_-]{12,}|"
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"
)


# Agents currently implemented and available for routing.
AVAILABLE_AGENTS = {agent.value for agent in AgentName}


def get_latest_user_message(state: FitnessState) -> str:
    """
    Extract the latest user message from conversation history.
    """

    for message in reversed(state.messages):
        if isinstance(message, HumanMessage):
            content = message.content

            if isinstance(content, str) and content.strip():
                return content.strip()

    raise ValueError("No valid user message found in FitnessState.")


def get_relevant_user_context(state: FitnessState) -> dict:
    """
    Collect only the user context relevant to supervisor routing.
    """

    previous_specialist_results = {
        agent: result
        for agent, result in {
            "workout": state.workout_result,
            "nutrition": state.nutrition_result,
            "micronutrient": state.micronutrient_result,
        }.items()
        if result
    }

    return {
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "dietary_preferences": state.dietary_preferences,
        "allergies": state.allergies,
        "previous_specialist_results": previous_specialist_results,
    }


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


def get_diagnostic_messages(recent_conversation: list[dict]) -> list[dict]:
    diagnostic_messages = []
    for message in recent_conversation[-5:]:
        content = message["content"]
        if (
            _SECRET_MARKER_PATTERN.search(content)
            or _SECRET_VALUE_PATTERN.search(content)
        ):
            content = "[REDACTED: possible secret]"
        else:
            content = content[:300]

        diagnostic_messages.append(
            {
                "role": message["role"],
                "content": content,
            }
        )
    return diagnostic_messages


def validate_supervisor_decision(
    decision: SupervisorDecision,
) -> SupervisorDecision:
    """
    Apply deterministic application-level routing validation.
    """

    selected_agents = {
        agent.value for agent in decision.selected_agents
    }

    unknown_agents = selected_agents - AVAILABLE_AGENTS

    if unknown_agents:
        raise ValueError(
            f"Supervisor selected unavailable agents: {unknown_agents}"
        )

    if decision.requires_clarification and decision.selected_agents:
        raise ValueError(
            "Cannot dispatch agents before clarification."
        )

    return decision


async def supervisor_agent(state: FitnessState) -> dict:
    """
    Supervisor node for the FitMind AI LangGraph workflow.

    Reads the user request and produces a structured
    multi-agent execution plan.
    """

    logger.info(
        "Supervisor started for user_id=%s",
        state.user_id,
    )

    try:
        # 1. Get the latest user request.
        user_message = get_latest_user_message(state)

        # 2. Collect relevant user context.
        user_context = get_relevant_user_context(state)

        # 3. Create the structured-output LLM.
        structured_llm = get_llm().with_structured_output(
            SupervisorDecision,
            method="function_calling",
        )

        # 4. Prepare the input for the Supervisor.
        human_input = {
            "user_request": user_message,
            "recent_conversation": get_recent_conversation(state),
            "user_context": user_context,
            "available_agents": sorted(AVAILABLE_AGENTS),
        }

        previous_specialist_results = user_context["previous_specialist_results"]
        logger.info(
            "Supervisor context diagnostics: thread_id=%s message_count=%d "
            "latest_messages=%s workout_result_populated=%s "
            "workout_status=%s nutrition_result_populated=%s "
            "micronutrient_result_populated=%s "
            "previous_specialist_results_included=%s",
            state.thread_id,
            len(state.messages),
            json.dumps(
                get_diagnostic_messages(human_input["recent_conversation"]),
                ensure_ascii=True,
            ),
            bool(state.workout_result),
            state.workout_result.get("status"),
            bool(state.nutrition_result),
            bool(state.micronutrient_result),
            sorted(previous_specialist_results),
        )

        # 5. Invoke the LLM.
        decision = await structured_llm.ainvoke(
            [
                SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT),
                HumanMessage(
                    content=json.dumps(human_input, default=str)
                ),
            ]
        )

        # 6. Validate the returned decision.
        decision = validate_supervisor_decision(decision)

        # 7. Convert the Pydantic model into JSON-compatible data.
        decision_data = decision.model_dump(mode="json")

        logger.info(
            "Supervisor completed. Intent=%s, Agents=%s",
            decision.user_intent,
            [agent.value for agent in decision.selected_agents],
        )

        # 8. Return partial updates to LangGraph state.
        return {
            "user_intent": decision.user_intent,
            "selected_agents": [
                agent.value for agent in decision.selected_agents
            ],
            "workflow_patterns": [
                pattern.value for pattern in decision.workflow_patterns
            ],
            "execution_plan": decision_data["execution_plan"],
            "supervisor_decision": decision_data,
            "requires_clarification": decision.requires_clarification,
            "clarification_question": decision.clarification_question,
            "safety_flags": decision.safety_flags,
            "requires_clinician_review": decision.requires_clinician_review,
        }

    except Exception:
        logger.exception("Supervisor execution failed.")
        raise
