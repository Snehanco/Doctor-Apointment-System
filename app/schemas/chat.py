from typing import Any, Literal
from pydantic import BaseModel, Field


class GraphRequest(BaseModel):
    action: Literal["info", "book", "cancel", "reschedule"]
    payload: dict[str, Any]


class UserMessageRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
