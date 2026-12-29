
import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.supervisor.prompts import SUPERVISOR_SYSTEM_PROMPT
from app.agents.supervisor.schemas import (
    AgentName,
    SupervisorDecision,
)
from app.core.llm import get_llm
from app.graph.state import FitnessState


logger = logging.getLogger(__name__)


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

    return {
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "dietary_preferences": state.dietary_preferences,
        "allergies": state.allergies,
    }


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
            SupervisorDecision
        )

        # 4. Prepare the input for the Supervisor.
        human_input = {
            "user_request": user_message,
            "user_context": user_context,
            "available_agents": sorted(AVAILABLE_AGENTS),
        }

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
