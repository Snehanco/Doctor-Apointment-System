from typing import Any, Optional
from typing_extensions import TypedDict


class AppointmentState(TypedDict):
    user_message: Optional[str]
    action: Optional[str]
    payload: dict[str, Any]
    tool_result: Any
    response: Optional[str]
    missing_fields: list[str]
    awaiting_confirmation: bool
    pending_action: Optional[str]
    pending_payload: dict[str, Any]
    confirmed: Optional[bool]
    next_step: Optional[str]
    session_context: dict[str, Any]
    chat_history: list[dict[str, str]]
