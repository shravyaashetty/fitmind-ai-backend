import asyncio
import json

from langchain_core.messages import HumanMessage

from app.agents.supervisor.agent import supervisor_agent
from app.graph.state import FitnessState


async def main() -> None:
    state = FitnessState(
        user_id=1,
        thread_id="manual-supervisor-check",
        messages=[
            HumanMessage(
                content="Create a beginner-friendly strength training plan for me. I can exercise four days per week."
            )
        ],
    )

    result = await supervisor_agent(state)

    print("Supervisor intent:", result["user_intent"])
    print("Selected agents:", result["selected_agents"])
    print("Workflow patterns:", result["workflow_patterns"])
    print("Execution plan:")
    print(json.dumps(result["execution_plan"], indent=2))


if __name__ == "__main__":
    asyncio.run(main())
