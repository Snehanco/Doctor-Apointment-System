from typing import Any
from pydantic import BaseModel, Field


class ChatResponse(BaseModel):
    success: bool = True
    message: str
    action: str | None = None
    awaiting_confirmation: bool = False
    missing_fields: list[str] = Field(default_factory=list)
    data: Any = None
    session_context: dict[str, Any] = Field(default_factory=dict)
