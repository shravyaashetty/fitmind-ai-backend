
from enum import Enum
from typing import Self

from pydantic import BaseModel, Field, ConfigDict, model_validator


# --------------------------------------------------
# 1. AVAILABLE AGENTS
# --------------------------------------------------

class AgentName(str, Enum):
    WORKOUT = "workout"
    NUTRITION = "nutrition"
    MICRONUTRIENT = "micronutrient"

    # Future agents: activate when implemented
    # RECOVERY = "recovery"
    # PROGRESS = "progress"
    # LAB_REPORT = "lab_report"


# --------------------------------------------------
# 2. WORKFLOW PATTERNS
# --------------------------------------------------

class WorkflowPattern(str, Enum):
    DIRECT = "direct"
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    CONDITIONAL = "conditional"
    ITERATIVE = "iterative"
    HUMAN_IN_THE_LOOP = "human_in_the_loop"
    HIERARCHICAL = "hierarchical"


# --------------------------------------------------
# 3. EXECUTION STRATEGY
# --------------------------------------------------

class ExecutionStep(BaseModel):
    """
    A single stage in the workflow.

    Multiple agents in one step can execute in parallel.
    Different steps execute according to dependencies.
    """

    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(
        description="Unique identifier for this execution step."
    )

    agents: list[AgentName] = Field(
        min_length=1,
        description="Agents participating in this execution step."
    )

    depends_on: list[str] = Field(
        default_factory=list,
        description="Step IDs that must complete before this step."
    )

    @model_validator(mode="after")
    def validate_unique_agents(self) -> Self:
        if len(self.agents) != len(set(self.agents)):
            raise ValueError("Duplicate agents in an execution step.")

        if len(self.depends_on) != len(set(self.depends_on)):
            raise ValueError("Duplicate step dependencies.")

        return self


# --------------------------------------------------
# 4. CONDITIONAL ROUTING
# --------------------------------------------------

class RoutingCondition(BaseModel):
    """
    Defines a conditional branch in the proposed workflow.
    """

    model_config = ConfigDict(extra="forbid")

    condition_id: str = Field(
        description="Unique identifier for this condition."
    )

    description: str = Field(
        description="Condition that determines the routing decision."
    )

    true_agents: list[AgentName] = Field(
        default_factory=list,
        description="Agents to activate when the condition is true."
    )

    false_agents: list[AgentName] = Field(
        default_factory=list,
        description="Agents to activate when the condition is false."
    )


# --------------------------------------------------
# 5. AGENT DEPENDENCIES
# --------------------------------------------------

class AgentDependency(BaseModel):
    """
    Describes dependencies between specialist agents.
    """

    model_config = ConfigDict(extra="forbid")

    dependent_agent: AgentName = Field(
        description="Agent that requires another agent's output."
    )

    prerequisite_agent: AgentName = Field(
        description="Agent whose output is required."
    )

    reason: str = Field(
        description="Why this dependency exists."
    )

    @model_validator(mode="after")
    def validate_dependency(self) -> Self:
        if self.dependent_agent == self.prerequisite_agent:
            raise ValueError("An agent cannot depend on itself.")

        return self


# --------------------------------------------------
# 6. SUPERVISOR DECISION
# --------------------------------------------------

class SupervisorDecision(BaseModel):
    """
    Complete structured decision produced by the Supervisor Agent.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    # Intent understanding
    user_intent: str = Field(
        description="Primary intent identified from the user's request."
    )

    intent_category: str = Field(
        description=(
            "Required category of the user's request, selected from the "
            "categories defined in the Supervisor prompt."
        )
    )

    # Agent selection
    selected_agents: list[AgentName] = Field(
        default_factory=list,
        description="All specialist agents potentially required."
    )

    # Workflow planning
    workflow_patterns: list[WorkflowPattern] = Field(
        default_factory=list,
        description="Workflow patterns required for this request."
    )

    execution_plan: list[ExecutionStep] = Field(
        default_factory=list,
        description="Ordered execution stages for the workflow."
    )

    routing_conditions: list[RoutingCondition] = Field(
        default_factory=list,
        description="Conditions that control dynamic routing."
    )

    dependencies: list[AgentDependency] = Field(
        default_factory=list,
        description="Dependencies between specialist agents."
    )

    # Clarification
    requires_clarification: bool = False

    clarification_question: str | None = Field(
        default=None,
        description="Question to ask when essential information is missing."
    )

    # Review and iteration
    requires_review: bool = Field(
        default=True,
        description="Whether specialist results require coordinator review."
    )

    max_review_iterations: int = Field(
        default=2,
        ge=0,
        le=5,
        description="Maximum permitted review and revision cycles."
    )

    # Human approval
    requires_human_approval: bool = False

    approval_reason: str | None = Field(
        default=None,
        description="Reason user confirmation is required."
    )

    # Health and safety
    safety_flags: list[str] = Field(
        default_factory=list,
        description="Identified safety concerns."
    )

    requires_clinician_review: bool = False

    # Operational explanation
    reasoning: str = Field(
        description="Concise explanation of the routing and planning decision."
    )

    # --------------------------------------------------
    # 7. CROSS-FIELD VALIDATION
    # --------------------------------------------------

    @model_validator(mode="after")
    def validate_workflow(self) -> Self:

        selected = set(self.selected_agents)

        # No duplicate selected agents
        if len(selected) != len(self.selected_agents):
            raise ValueError("Duplicate selected agents are not allowed.")

        # Validate execution step IDs
        step_ids = [step.step_id for step in self.execution_plan]

        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Execution step IDs must be unique.")

        known_steps = set(step_ids)

        # Validate execution plan
        plan_agents = set()

        for step in self.execution_plan:

            if not set(step.agents).issubset(selected):
                raise ValueError(
                    "Execution steps contain unselected agents."
                )

            plan_agents.update(step.agents)

            for dependency in step.depends_on:
                if dependency not in known_steps:
                    raise ValueError(
                        f"Unknown execution dependency: {dependency}"
                    )

                if dependency == step.step_id:
                    raise ValueError(
                        "An execution step cannot depend on itself."
                    )

        # Validate conditional routes
        for condition in self.routing_conditions:

            branch_agents = (
                set(condition.true_agents)
                | set(condition.false_agents)
            )

            if not branch_agents.issubset(selected):
                raise ValueError(
                    "Conditional routes contain unselected agents."
                )

        # Validate agent dependencies
        for dependency in self.dependencies:

            if dependency.dependent_agent not in selected:
                raise ValueError(
                    "Dependent agent must be selected."
                )

            if dependency.prerequisite_agent not in selected:
                raise ValueError(
                    "Prerequisite agent must be selected."
                )

        # Every selected agent must be represented in the plan
        # or in a conditional branch.
        represented_agents = set(plan_agents)

        for condition in self.routing_conditions:
            represented_agents.update(condition.true_agents)
            represented_agents.update(condition.false_agents)

        if represented_agents != selected:
            raise ValueError(
                "Every selected agent must appear in the execution "
                "plan or a conditional routing branch."
            )

        # Clarification validation
        if self.requires_clarification:
            if not self.clarification_question:
                raise ValueError(
                    "A clarification question is required."
                )

            if selected:
                raise ValueError(
                    "Agents cannot execute before clarification."
                )

        elif self.clarification_question is not None:
            raise ValueError(
                "Clarification question must be None when "
                "clarification is not required."
            )

        # Human approval validation
        if self.requires_human_approval and not self.approval_reason:
            raise ValueError(
                "Approval reason is required."
            )

        if not self.requires_human_approval and self.approval_reason:
            raise ValueError(
                "Approval reason must be None when approval is not required."
            )

        # No unnecessary workflow patterns
        if not selected and self.workflow_patterns:
            if self.workflow_patterns != []:
                raise ValueError(
                    "Workflow patterns must be empty when no agents are selected."
                )

        # Validate workflow dependency graph for cycles
        graph = {
            step.step_id: step.depends_on
            for step in self.execution_plan
        }

        visited = set()
        visiting = set()

        def visit(step_id: str):

            if step_id in visiting:
                raise ValueError(
                    "Circular execution dependencies detected."
                )

            if step_id in visited:
                return

            visiting.add(step_id)

            for dependency in graph[step_id]:
                visit(dependency)

            visiting.remove(step_id)
            visited.add(step_id)

        for step_id in graph:
            visit(step_id)

        return self
