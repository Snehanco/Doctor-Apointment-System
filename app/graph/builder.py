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

You may also receive session context from earlier conversation turns.
Use it when the user refers to things indirectly, such as:
- "my appointments"
- "the same doctor"
- "that appointment"
- "reschedule it"
- "book it for tomorrow"

Guidelines:
- If the user asks to book an appointment, choose action = book.
- If the user asks to cancel an appointment, choose action = cancel.
- If the user asks to move, change, postpone, or reschedule an appointment, choose action = reschedule.
- If the user asks about doctors, appointments, or slot availability, choose action = info.
- Extract all fields that are explicitly provided.
- If the message refers to prior context, use the provided session context.
- Do not invent values that are not present in either the message or session context.
- If something important is missing, still choose the best action and leave missing fields as null.
- message_for_user should briefly summarize what you understood.
"""

WRITE_ACTIONS = {"book", "cancel", "reschedule"}

REQUIRED_FIELDS = {
    "book": ["patient_id", "doctor_id", "date", "time"],
    "cancel": ["patient_id", "appointment_id"],
    "reschedule": ["patient_id", "appointment_id", "new_date", "new_time"],
    "info:list_doctors_by_specialization": ["specialization"],
    "info:view_patient_appointments": ["patient_id"],
    "info:check_slot_availability": ["doctor_id", "date", "time"],
}


def detect_confirmation(user_message: str) -> str:
    text = (user_message or "").strip().lower()

    yes_values = {
        "yes",
        "y",
        "confirm",
        "confirmed",
        "go ahead",
        "sure",
        "okay",
        "ok",
        "proceed",
    }
    no_values = {"no", "n", "cancel", "stop", "don't", "do not", "nope"}

    if text in yes_values:
        return "yes"
    if text in no_values:
        return "no"
    return "unknown"


def get_missing_fields(action: str | None, payload: dict) -> list[str]:
    if action == "info":
        operation = payload.get("operation")
        if not operation:
            return ["operation"]
        required = REQUIRED_FIELDS.get(f"info:{operation}", [])
        return [field for field in required if not payload.get(field)]

    required = REQUIRED_FIELDS.get(action or "", [])
    return [field for field in required if not payload.get(field)]


def build_clarification_message(action: str | None, missing_fields: list[str]) -> str:
    if action == "book":
        return f"I can help book the appointment, but I still need: {', '.join(missing_fields)}."
    if action == "cancel":
        return f"I can help cancel the appointment, but I still need: {', '.join(missing_fields)}."
    if action == "reschedule":
        return f"I can help reschedule the appointment, but I still need: {', '.join(missing_fields)}."
    if action == "info":
        return f"I can help with that, but I still need: {', '.join(missing_fields)}."
    return "I need a few more details to continue."


def build_confirmation_message(action: str | None, payload: dict) -> str:
    if action == "book":
        return (
            f"Please confirm: book an appointment for patient {payload.get('patient_id')} "
            f"with doctor {payload.get('doctor_id')} on {payload.get('date')} at {payload.get('time')}? "
            f"Reply yes or no."
        )
    if action == "cancel":
        return (
            f"Please confirm: cancel appointment {payload.get('appointment_id')} "
            f"for patient {payload.get('patient_id')}? Reply yes or no."
        )
    if action == "reschedule":
        return (
            f"Please confirm: reschedule appointment {payload.get('appointment_id')} "
            f"for patient {payload.get('patient_id')} to {payload.get('new_date')} at {payload.get('new_time')}? "
            f"Reply yes or no."
        )
    return "Please confirm by replying yes or no."


def supervisor_node(state: AppointmentState) -> dict:
    user_message = state.get("user_message", "")
    session_context = state.get("session_context", {})
    chat_history = state.get("chat_history", [])

    if state.get("awaiting_confirmation"):
        decision = detect_confirmation(user_message)

        if decision == "yes":
            return {
                "action": state.get("pending_action"),
                "payload": state.get("pending_payload", {}),
                "awaiting_confirmation": False,
                "pending_action": None,
                "pending_payload": {},
                "confirmed": True,
                "response": "Confirmed. Processing your request now.",
            }

        if decision == "no":
            return {
                "action": "done",
                "payload": {},
                "awaiting_confirmation": False,
                "pending_action": None,
                "pending_payload": {},
                "confirmed": False,
                "tool_result": {
                    "success": False,
                    "message": "User declined confirmation.",
                },
                "response": "Okay, I won't make any changes.",
            }

        return {
            "action": "done",
            "payload": state.get("pending_payload", {}),
            "awaiting_confirmation": True,
            "pending_action": state.get("pending_action"),
            "pending_payload": state.get("pending_payload", {}),
            "confirmed": None,
            "response": "Please reply with yes or no so I can continue.",
        }

    history_text = "\n".join(
        [f"{item['role']}: {item['message']}" for item in chat_history[-6:]]
    )

    context_text = "\n".join(
        [f"{key}: {value}" for key, value in session_context.items() if value]
    )

    decision = supervisor_chain.invoke(
        [
            {"role": "system", "content": SUPERVISOR_PROMPT},
            {
                "role": "system",
                "content": f"Session context:\n{context_text if context_text else 'None'}",
            },
            {
                "role": "system",
                "content": f"Recent chat history:\n{history_text if history_text else 'None'}",
            },
            {"role": "user", "content": user_message},
        ]
    )

    payload = {
        "operation": decision.operation,
        "patient_id": decision.patient_id or session_context.get("patient_id"),
        "doctor_id": decision.doctor_id or session_context.get("doctor_id"),
        "specialization": decision.specialization
        or session_context.get("specialization"),
        "appointment_id": decision.appointment_id
        or session_context.get("appointment_id"),
        "date": decision.date or session_context.get("date"),
        "time": decision.time or session_context.get("time"),
        "new_date": decision.new_date,
        "new_time": decision.new_time,
    }

    return {
        "action": decision.action,
        "payload": payload,
        "response": decision.message_for_user,
        "confirmed": None,
    }


def validation_node(state: AppointmentState) -> dict:
    action = state.get("action")
    payload = state.get("payload", {})
    confirmed = state.get("confirmed", False)

    if action == "done":
        return {"next_step": "done"}

    if action == "unsupported":
        return {"next_step": "unsupported"}

    missing_fields = get_missing_fields(action, payload)
    if missing_fields:
        return {
            "missing_fields": missing_fields,
            "next_step": "clarification",
        }

    if action in WRITE_ACTIONS and not confirmed:
        return {
            "awaiting_confirmation": True,
            "pending_action": action,
            "pending_payload": payload,
            "next_step": "confirmation",
        }

    if action == "info":
        return {"next_step": "info_agent"}
    if action == "book":
        return {"next_step": "booking_agent"}
    if action == "cancel":
        return {"next_step": "cancellation_agent"}
    if action == "reschedule":
        return {"next_step": "rescheduling_agent"}

    return {"next_step": "unsupported"}


def route_after_validation(
    state: AppointmentState,
) -> Literal[
    "clarification",
    "confirmation",
    "info_agent",
    "booking_agent",
    "cancellation_agent",
    "rescheduling_agent",
    "unsupported",
    "done",
]:
    return state.get("next_step", "unsupported")


def clarification_node(state: AppointmentState) -> dict:
    message = build_clarification_message(
        state.get("action"),
        state.get("missing_fields", []),
    )
    return {
        "tool_result": {
            "success": False,
            "message": "Missing required details.",
            "missing_fields": state.get("missing_fields", []),
        },
        "response": message,
    }


def confirmation_node(state: AppointmentState) -> dict:
    message = build_confirmation_message(
        state.get("pending_action"),
        state.get("pending_payload", {}),
    )
    return {
        "tool_result": {
            "success": True,
            "message": "Confirmation required before write action.",
            "pending_action": state.get("pending_action"),
            "pending_payload": state.get("pending_payload", {}),
        },
        "response": message,
    }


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
    result = book_appointment.invoke(
        {
            "patient_id": payload["patient_id"],
            "doctor_id": payload["doctor_id"],
            "date": payload["date"],
            "time": payload["time"],
        }
    )
    return {
        "tool_result": result,
        "response": "Booking request completed.",
    }


def cancellation_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    result = cancel_appointment.invoke(
        {
            "patient_id": payload["patient_id"],
            "appointment_id": payload["appointment_id"],
        }
    )
    return {
        "tool_result": result,
        "response": "Cancellation request completed.",
    }


def rescheduling_agent_node(state: AppointmentState) -> dict:
    payload = state.get("payload", {})
    result = reschedule_appointment.invoke(
        {
            "patient_id": payload["patient_id"],
            "appointment_id": payload["appointment_id"],
            "new_date": payload["new_date"],
            "new_time": payload["new_time"],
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
        "response": "I couldn't understand that request well enough to continue.",
    }


def done_node(state: AppointmentState) -> dict:
    return {
        "tool_result": state.get("tool_result"),
        "response": state.get("response"),
    }


def build_graph():
    graph = StateGraph(AppointmentState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("validation", validation_node)
    graph.add_node("clarification", clarification_node)
    graph.add_node("confirmation", confirmation_node)
    graph.add_node("info_agent", info_agent_node)
    graph.add_node("booking_agent", booking_agent_node)
    graph.add_node("cancellation_agent", cancellation_agent_node)
    graph.add_node("rescheduling_agent", rescheduling_agent_node)
    graph.add_node("unsupported", unsupported_node)
    graph.add_node("done", done_node)

    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", "validation")

    graph.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "clarification": "clarification",
            "confirmation": "confirmation",
            "info_agent": "info_agent",
            "booking_agent": "booking_agent",
            "cancellation_agent": "cancellation_agent",
            "rescheduling_agent": "rescheduling_agent",
            "unsupported": "unsupported",
            "done": "done",
        },
    )

    graph.add_edge("clarification", END)
    graph.add_edge("confirmation", END)
    graph.add_edge("info_agent", END)
    graph.add_edge("booking_agent", END)
    graph.add_edge("cancellation_agent", END)
    graph.add_edge("rescheduling_agent", END)
    graph.add_edge("unsupported", END)
    graph.add_edge("done", END)

    return graph.compile()
