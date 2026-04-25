from typing import Optional
from typing_extensions import TypedDict


class AppointmentState(TypedDict):
    user_message: str
    patient_id: Optional[str]
    route: Optional[str]
    response: Optional[str]
