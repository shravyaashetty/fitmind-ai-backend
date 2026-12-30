from pydantic import BaseModel, ConfigDict, Field


class AICoachChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    thread_id: str | None = Field(default=None, min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=10000)


class AICoachChatResponse(BaseModel):
    thread_id: str
    final_response: str | None = None
    workout_result: dict = Field(default_factory=dict)
    nutrition_result: dict = Field(default_factory=dict)
    micronutrient_result: dict = Field(default_factory=dict)
