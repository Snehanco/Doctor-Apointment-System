from typing import Literal

from langgraph.graph import START, END, StateGraph

from app.graph.state import AppointmentState
from app.services.llm_service import LLMService
from app.tools.appointment_tools import (
    list_all_doctors,
    list_doctors_by_specialization,
    view_patient_appointments,
    check_slot_availability,
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
)

llm_service = LLMService()
supervisor_chain = llm_service.get_supervisor_chain()


SUPERVISOR_PROMPT = """
You are the supervisor for a doctor appointment assistant.

Your job is to analyze the user's message and return a structured routing decision.

Allowed actions:
- info
- book
- cancel
- reschedule
- unsupported

For info requests, allowed operations are:
- list_all_doctors
- list_doctors_by_specialization
- view_patient_appointments
- check_slot_availability

Guidelines:
- If the user asks to book an appointment, choose action = book.
- If the user asks to cancel an appointment, choose action = cancel.
- If the user asks to move, change, postpone, or reschedule an appointment, choose action = reschedule.
- If the user asks about doctors, appointments, or slot availability, choose action = info.
- Extract all fields that are explicitly provided.
- Do not invent values that are not present.
- If something important is missing, still choose the best action and leave missing fields as null.
- message_for_user should briefly summarize what you understood.
"""


def supervisor_node(state: AppointmentState) -> dict:
    user_message = state.get("user_message", "")

    decision = supervisor_chain.invoke(
        [
            {"role": "system", "content": SUPERVISOR_PROMPT},
            {"role": "user", "content": user_message},
        ]
    )

    payload = {
        "operation": decision.operation,
        "patient_id": decision.patient_id,
        "doctor_id": decision.doctor_id,
        "specialization": decision.specialization,
        "appointment_id": decision.appointment_id,
        "date": decision.date,
        "time": decision.time,
        "new_date": decision.new_date,
        "new_time": decision.new_time,
    }

    return {
        "action": decision.action,
        "payload": payload,
        "response": decision.message_for_user,
    }


def route_action(
    state: AppointmentState,
) -> Literal[
    "info_agent",
    "booking_agent",
    "cancellation_agent",
    "rescheduling_agent",
    "unsupported",
]:
    action = state.get("action")

    if action == "info":
        return "info_agent"
    if action == "book":
        return "booking_agent"
    if action == "cancel":
        return "cancellation_agent"
    if action == "reschedule":
        return "rescheduling_agent"
    return "unsupported"


def info_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    operation = payload.get("operation")

    if operation == "list_all_doctors":
        result = list_all_doctors.invoke({})
    elif operation == "list_doctors_by_specialization":
        specialization = payload.get("specialization")
        if not specialization:
            result = {"success": False, "message": "Specialization is required."}
        else:
            result = list_doctors_by_specialization.invoke(
                {"specialization": specialization}
            )
    elif operation == "view_patient_appointments":
        patient_id = payload.get("patient_id")
        if not patient_id:
            result = {"success": False, "message": "Patient ID is required."}
        else:
            result = view_patient_appointments.invoke({"patient_id": patient_id})
    elif operation == "check_slot_availability":
        doctor_id = payload.get("doctor_id")
        date = payload.get("date")
        time = payload.get("time")

        if not all([doctor_id, date, time]):
            result = {
                "success": False,
                "message": "doctor_id, date, and time are required.",
            }
        else:
            result = check_slot_availability.invoke(
                {
                    "doctor_id": doctor_id,
                    "date": date,
                    "time": time,
                }
            )
    else:
        result = {"success": False, "message": "Unsupported info operation."}

    return {
        "tool_result": result,
        "response": state.get("response"),
    }


def booking_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    patient_id = payload.get("patient_id")
    doctor_id = payload.get("doctor_id")
    date = payload.get("date")
    time = payload.get("time")

    if not all([patient_id, doctor_id, date, time]):
        return {
            "tool_result": {
                "success": False,
                "message": "patient_id, doctor_id, date, and time are required for booking.",
            },
            "response": "Booking request is missing some required details.",
        }

    result = book_appointment.invoke(
        {
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "date": date,
            "time": time,
        }
    )

    return {
        "tool_result": result,
        "response": "Booking request completed.",
    }


def cancellation_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    patient_id = payload.get("patient_id")
    appointment_id = payload.get("appointment_id")

    if not all([patient_id, appointment_id]):
        return {
            "tool_result": {
                "success": False,
                "message": "patient_id and appointment_id are required for cancellation.",
            },
            "response": "Cancellation request is missing some required details.",
        }

    result = cancel_appointment.invoke(
        {
            "patient_id": patient_id,
            "appointment_id": appointment_id,
        }
    )

    return {
        "tool_result": result,
        "response": "Cancellation request completed.",
    }


def rescheduling_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    patient_id = payload.get("patient_id")
    appointment_id = payload.get("appointment_id")
    new_date = payload.get("new_date")
    new_time = payload.get("new_time")

    if not all([patient_id, appointment_id, new_date, new_time]):
        return {
            "tool_result": {
                "success": False,
                "message": "patient_id, appointment_id, new_date, and new_time are required for rescheduling.",
            },
            "response": "Rescheduling request is missing some required details.",
        }

    result = reschedule_appointment.invoke(
        {
            "patient_id": patient_id,
            "appointment_id": appointment_id,
            "new_date": new_date,
            "new_time": new_time,
        }
    )

    return {
        "tool_result": result,
        "response": "Rescheduling request completed.",
    }


def unsupported_node(state: AppointmentState) -> dict:
    return {
        "tool_result": {
            "success": False,
            "message": "The request could not be mapped to a supported appointment action.",
        },
        "response": "Unsupported action received.",
    }


def build_graph():
    graph = StateGraph(AppointmentState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("info_agent", info_agent_node)
    graph.add_node("booking_agent", booking_agent_node)
    graph.add_node("cancellation_agent", cancellation_agent_node)
    graph.add_node("rescheduling_agent", rescheduling_agent_node)
    graph.add_node("unsupported", unsupported_node)

    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_action,
        {
            "info_agent": "info_agent",
            "booking_agent": "booking_agent",
            "cancellation_agent": "cancellation_agent",
            "rescheduling_agent": "rescheduling_agent",
            "unsupported": "unsupported",
        },
    )

    graph.add_edge("info_agent", END)
    graph.add_edge("booking_agent", END)
    graph.add_edge("cancellation_agent", END)
    graph.add_edge("rescheduling_agent", END)
    graph.add_edge("unsupported", END)

    return graph.compile()
