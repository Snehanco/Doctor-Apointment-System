from typing import Optional
from pydantic import BaseModel, Field


class DoctorRecord(BaseModel):
    appointment_id: str
    patient_id: Optional[str] = None
    doctor_id: str
    doctor_name: str
    specialization: str
    date: str
    time: str
    status: str
    is_available: bool


class BookAppointmentRequest(BaseModel):
    patient_id: str = Field(..., min_length=1)
    doctor_id: str = Field(..., min_length=1)
    date: str = Field(..., min_length=1)
    time: str = Field(..., min_length=1)


class CancelAppointmentRequest(BaseModel):
    patient_id: str = Field(..., min_length=1)
    appointment_id: str = Field(..., min_length=1)


class RescheduleAppointmentRequest(BaseModel):
    patient_id: str = Field(..., min_length=1)
    appointment_id: str = Field(..., min_length=1)
    new_date: str = Field(..., min_length=1)
    new_time: str = Field(..., min_length=1)


class AppointmentActionResponse(BaseModel):
    success: bool
    message: str
    data: dict | None = None
