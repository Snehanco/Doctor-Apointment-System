from typing import Literal, Optional
from pydantic import BaseModel, Field


class SupervisorDecision(BaseModel):
    action: Literal["info", "book", "cancel", "reschedule", "unsupported"] = Field(
        ..., description="The main intent of the user's request."
    )
    operation: Optional[str] = Field(
        default=None,
        description="Specific operation for info requests such as list_all_doctors, list_doctors_by_specialization, view_patient_appointments, check_slot_availability.",
    )
    patient_id: Optional[str] = None
    doctor_id: Optional[str] = None
    specialization: Optional[str] = None
    appointment_id: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    new_date: Optional[str] = None
    new_time: Optional[str] = None
    message_for_user: str = Field(
        ..., description="A short explanation of what the assistant understood."
    )
