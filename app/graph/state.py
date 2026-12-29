
import operator
from typing import Annotated

from pydantic import BaseModel, Field, ConfigDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class FitnessState(BaseModel):

    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )

    # User and conversation
    user_id: int | None = None
    thread_id: str | None = None

    # Conversation history
    messages: Annotated[list[BaseMessage], add_messages] = Field(
        default_factory=list
    )

    # User context
    user_profile: dict = Field(default_factory=dict)
    fitness_goals: dict = Field(default_factory=dict)
    dietary_preferences: dict = Field(default_factory=dict)
    allergies: list[str] = Field(default_factory=list)
    user_memory: list[dict] = Field(default_factory=list)

    # Health information
    wearable_data: dict = Field(default_factory=dict)
    lab_results: list[dict] = Field(default_factory=list)
    confirmed_observations: list[dict] = Field(default_factory=list)

    # Supervisor orchestration
    user_intent: str | None = None
    selected_agents: list[str] = Field(default_factory=list)
    workflow_patterns: list[str] = Field(default_factory=list)
    execution_plan: list[dict] = Field(default_factory=list)
    supervisor_decision: dict = Field(default_factory=dict)
    requires_clarification: bool = False
    clarification_question: str | None = None

    # Agent outputs
    workout_result: dict = Field(default_factory=dict)
    nutrition_result: dict = Field(default_factory=dict)
    micronutrient_result: dict = Field(default_factory=dict)
    combined_result: dict = Field(default_factory=dict)

    # Future agents
    recovery_result: dict = Field(default_factory=dict)
    progress_result: dict = Field(default_factory=dict)
    lab_analysis_result: dict = Field(default_factory=dict)

    # Knowledge retrieval
    retrieved_evidence: Annotated[list[dict], operator.add] = Field(
        default_factory=list
    )

    # Safety and response
    safety_flags: Annotated[list[str], operator.add] = Field(
        default_factory=list
    )
    requires_clinician_review: bool = False
    final_response: str | None = None
    response_status: str = "pending"
