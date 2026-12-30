import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.ai_coach import AICoachChatRequest, AICoachChatResponse
from app.services.ai_coach_service import (
    ConversationNotFoundError,
    run_ai_coach,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ai-coach",
    tags=["AI Coach"],
)


@router.post(
    "/chat",
    response_model=AICoachChatResponse,
)
async def chat(
    request: AICoachChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AICoachChatResponse:
    db.close()

    try:
        result = await run_ai_coach(
            user_id=current_user.id,
            thread_id=request.thread_id,
            latest_user_message=request.message,
        )
    except ConversationNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or inactive.",
        ) from None
    except Exception:
        logger.error("AI Coach service request failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI Coach is temporarily unavailable.",
        ) from None

    return AICoachChatResponse(**result)
