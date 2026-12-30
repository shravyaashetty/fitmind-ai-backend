import logging

from langchain_core.messages import HumanMessage

from app.core.database import SessionLocal
from app.graph.builder import fitness_graph
from app.graph.state import FitnessState
from app.services.ai_coach_context import load_ai_coach_context
from app.models.conversation_message import ConversationMessage
from app.models.conversation_session import ConversationSession


logger = logging.getLogger(__name__)


class ConversationNotFoundError(Exception):
    """Raised when a conversation is missing, inactive, or not user-owned."""


def _parse_conversation_id(thread_id: str) -> int:
    try:
        conversation_id = int(thread_id)
    except ValueError:
        raise ConversationNotFoundError from None

    if conversation_id <= 0 or conversation_id > 2_147_483_647:
        raise ConversationNotFoundError

    return conversation_id


def _load_state_and_conversation(
    user_id: int,
    thread_id: str | None,
    latest_user_message: str,
) -> tuple[FitnessState, int, bool]:
    db = SessionLocal()
    created = False
    try:
        if thread_id is None:
            conversation = ConversationSession(
                user_id=user_id,
                title=latest_user_message[:200],
                status="active",
            )
            db.add(conversation)
            db.flush()
            created = True
        else:
            conversation_id = _parse_conversation_id(thread_id)
            conversation = db.query(ConversationSession).filter(
                ConversationSession.id == conversation_id,
                ConversationSession.user_id == user_id,
                ConversationSession.status == "active",
            ).first()
            if conversation is None:
                raise ConversationNotFoundError

        state = load_ai_coach_context(user_id, db)
        conversation_id = conversation.id
        if created:
            db.commit()

        return state, conversation_id, created
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _save_turn(
    user_id: int,
    conversation_id: int,
    user_message: str,
    assistant_response: str | None,
) -> None:
    db = SessionLocal()
    try:
        conversation = db.query(ConversationSession).filter(
            ConversationSession.id == conversation_id,
            ConversationSession.user_id == user_id,
            ConversationSession.status == "active",
        ).first()
        if conversation is None:
            raise ConversationNotFoundError

        db.add(
            ConversationMessage(
                conversation_session_id=conversation_id,
                role="user",
                content=user_message,
            )
        )
        if assistant_response is not None:
            db.add(
                ConversationMessage(
                    conversation_session_id=conversation_id,
                    role="assistant",
                    content=assistant_response,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _delete_empty_conversation(user_id: int, conversation_id: int) -> None:
    db = SessionLocal()
    try:
        db.query(ConversationSession).filter(
            ConversationSession.id == conversation_id,
            ConversationSession.user_id == user_id,
        ).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Failed to clean up an empty AI Coach conversation")
    finally:
        db.close()


async def run_ai_coach(
    user_id: int,
    thread_id: str | None,
    latest_user_message: str,
) -> dict:
    """Load a conversation, run one turn, and persist the completed exchange."""

    state, conversation_id, created = _load_state_and_conversation(
        user_id,
        thread_id,
        latest_user_message,
    )

    graph_thread_id = str(conversation_id)
    graph_input = {
        "user_id": user_id,
        "thread_id": graph_thread_id,
        "messages": [HumanMessage(content=latest_user_message)],
        "user_profile": state.user_profile,
        "fitness_goals": state.fitness_goals,
        "dietary_preferences": state.dietary_preferences,
        "user_memory": state.user_memory,
    }

    try:
        result = await fitness_graph.ainvoke(
            graph_input,
            config={"configurable": {"thread_id": graph_thread_id}},
        )
        assistant_response = result.get("final_response")
        _save_turn(
            user_id,
            conversation_id,
            latest_user_message,
            assistant_response,
        )
    except Exception:
        if created:
            _delete_empty_conversation(user_id, conversation_id)
        raise

    return {
        "thread_id": graph_thread_id,
        "final_response": assistant_response,
        "workout_result": result.get("workout_result", {}),
        "nutrition_result": result.get("nutrition_result", {}),
        "micronutrient_result": result.get("micronutrient_result", {}),
    }
