from pydantic import BaseModel


class SessionContext(BaseModel):
    patient_id: str | None = None
    doctor_id: str | None = None
    appointment_id: str | None = None
    specialization: str | None = None
    date: str | None = None
    time: str | None = None
    new_date: str | None = None
    new_time: str | None = None
    last_action: str | None = None
    last_operation: str | None = None
