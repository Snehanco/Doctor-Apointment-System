from langchain_core.tools import tool

from app.services.appointment_service import AppointmentService

service = AppointmentService()


@tool
def list_all_doctors() -> list[dict]:
    """List all unique doctors with their specialization."""
    return service.list_all_doctors()


@tool
def list_doctors_by_specialization(specialization: str) -> list[dict]:
    """List doctors for a given specialization."""
    return service.list_doctors_by_specialization(specialization)


@tool
def view_patient_appointments(patient_id: str) -> list[dict]:
    """View all booked appointments for a given patient."""
    return service.view_patient_appointments(patient_id)


@tool
def check_slot_availability(doctor_id: str, date: str, time: str) -> dict:
    """Check whether a doctor's slot is available for a date and time."""
    return service.check_slot_availability(doctor_id, date, time)


@tool
def book_appointment(patient_id: str, doctor_id: str, date: str, time: str) -> dict:
    """Book an appointment for a patient with a doctor at a specific date and time."""
    return service.book_appointment(patient_id, doctor_id, date, time)


@tool
def cancel_appointment(patient_id: str, appointment_id: str) -> dict:
    """Cancel a booked appointment for a patient."""
    return service.cancel_appointment(patient_id, appointment_id)


@tool
def reschedule_appointment(
    patient_id: str,
    appointment_id: str,
    new_date: str,
    new_time: str,
) -> dict:
    """Reschedule an existing appointment to a new date and time."""
    return service.reschedule_appointment(
        patient_id, appointment_id, new_date, new_time
    )
