from fastapi import APIRouter, Query

from app.schemas.appointment import (
    BookAppointmentRequest,
    CancelAppointmentRequest,
    RescheduleAppointmentRequest,
    AppointmentActionResponse,
)
from app.services.appointment_service import AppointmentService

router = APIRouter(prefix="/appointments", tags=["appointments"])
service = AppointmentService()


@router.get("/doctors")
def get_doctors(specialization: str | None = Query(default=None)):
    if specialization:
        return {
            "success": True,
            "data": service.list_doctors_by_specialization(specialization),
        }
    return {
        "success": True,
        "data": service.list_all_doctors(),
    }


@router.get("/patients/{patient_id}")
def get_patient_appointments(patient_id: str):
    return {
        "success": True,
        "data": service.view_patient_appointments(patient_id),
    }


@router.get("/availability")
def check_availability(doctor_id: str, date: str, time: str):
    result = service.check_slot_availability(doctor_id, date, time)
    return result


@router.post("/book", response_model=AppointmentActionResponse)
def book_appointment(payload: BookAppointmentRequest):
    result = service.book_appointment(
        patient_id=payload.patient_id,
        doctor_id=payload.doctor_id,
        date=payload.date,
        time=payload.time,
    )
    return AppointmentActionResponse(**result)


@router.post("/cancel", response_model=AppointmentActionResponse)
def cancel_appointment(payload: CancelAppointmentRequest):
    result = service.cancel_appointment(
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
    )
    return AppointmentActionResponse(**result)


@router.post("/reschedule", response_model=AppointmentActionResponse)
def reschedule_appointment(payload: RescheduleAppointmentRequest):
    result = service.reschedule_appointment(
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
        new_date=payload.new_date,
        new_time=payload.new_time,
    )
    return AppointmentActionResponse(**result)
