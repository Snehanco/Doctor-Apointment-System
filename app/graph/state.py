from typing import Any, Optional
from typing_extensions import TypedDict


class AppointmentState(TypedDict):
    user_message: Optional[str]
    action: Optional[str]
    payload: dict[str, Any]
    tool_result: Any
    response: Optional[str]
