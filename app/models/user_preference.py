from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    preferred_workout_time: Mapped[str | None] = mapped_column(String(50), nullable=True)
    preferred_diet: Mapped[str | None] = mapped_column(String(100), nullable=True)
    coaching_style: Mapped[str | None] = mapped_column(String(50), nullable=True)
    units: Mapped[str] = mapped_column(String(20), default="metric", nullable=False)
    additional_preferences: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
