from datetime import date, datetime
from decimal import Decimal

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.graph.state import FitnessState
from app.models.fitness_goal import FitnessGoal
from app.models.user import User
from app.models.user_memory import UserMemory
from app.models.user_preference import UserPreference
from app.models.user_profile import UserProfile


def _serializable(value):
    if isinstance(value, (date, datetime, Decimal)):
        return str(value)
    return value


def load_ai_coach_context(user_id: int, db: Session) -> FitnessState:
    """Load persisted user context into the AI Coach graph state."""

    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user_id
    ).first()

    goals = db.query(FitnessGoal).filter(
        FitnessGoal.user_id == user_id
    ).all()

    preference = db.query(UserPreference).filter(
        UserPreference.user_id == user_id
    ).first()

    memories = db.query(UserMemory).filter(
        UserMemory.user_id == user_id
    ).all()

    user_profile = {}
    if profile is not None:
        user_profile = {
            "date_of_birth": _serializable(profile.date_of_birth),
            "height_cm": profile.height_cm,
            "current_weight_kg": profile.current_weight_kg,
            "fitness_level": profile.fitness_level,
            "gender": profile.gender,
        }

    fitness_goals = {
        "goals": [
            {
                "goal_type": goal.goal_type,
                "target_value": _serializable(goal.target_value),
                "current_value": _serializable(goal.current_value),
                "unit": goal.unit,
                "description": goal.description,
                "start_date": _serializable(goal.start_date),
                "target_date": _serializable(goal.target_date),
                "is_completed": goal.is_completed,
            }
            for goal in goals
        ]
    }

    dietary_preferences = {}
    if preference is not None:
        dietary_preferences = {
            "preferred_workout_time": preference.preferred_workout_time,
            "preferred_diet": preference.preferred_diet,
            "coaching_style": preference.coaching_style,
            "units": preference.units,
            "additional_preferences": preference.additional_preferences,
        }

    user_memory = [
        {
            "memory_type": memory.memory_type,
            "memory_text": memory.memory_text,
            "source": memory.source,
            "created_at": _serializable(memory.created_at),
        }
        for memory in memories
    ]

    return FitnessState(
        user_id=user_id,
        user_profile=user_profile,
        fitness_goals=fitness_goals,
        dietary_preferences=dietary_preferences,
        user_memory=user_memory,
    )


def get_ai_coach_context(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FitnessState:
    """FastAPI dependency that loads context for the authenticated user."""

    return load_ai_coach_context(current_user.id, db)
