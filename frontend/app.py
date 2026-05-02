import uuid
from typing import Any

import pandas as pd
import requests
import streamlit as st

API_BASE = "http://localhost:8000/api/v1/chat"
INVOKE_URL = f"{API_BASE}/invoke"
CLEAR_SESSION_URL = f"{API_BASE}/session/{{session_id}}"

st.set_page_config(
    page_title="Doctor Appointment Assistant",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .main .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1.5rem;
            max-width: 1100px;
        }
        .hero {
            padding: 1.2rem 1.3rem;
            border: 1px solid rgba(120,120,120,0.18);
            border-radius: 18px;
            background: linear-gradient(135deg, rgba(14,165,233,0.10), rgba(16,185,129,0.08));
            margin-bottom: 1rem;
        }
        .hero h1 {
            margin: 0;
            font-size: 2rem;
        }
        .hero p {
            margin: 0.45rem 0 0 0;
            color: rgba(250,250,250,0.78);
        }
        .soft-card {
            padding: 0.9rem 1rem;
            border: 1px solid rgba(120,120,120,0.18);
            border-radius: 16px;
            background: rgba(255,255,255,0.03);
        }
        .status-chip {
            display: inline-block;
            padding: 0.25rem 0.6rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid rgba(120,120,120,0.18);
            background: rgba(255,255,255,0.05);
            margin-bottom: 0.75rem;
        }
        .small-muted {
            font-size: 0.92rem;
            opacity: 0.8;
        }
    </style>
    """,
    unsafe_allow_html=True,
)
# Streamlit supports rendering HTML in markdown when unsafe_allow_html=True, but the docs caution that custom HTML affects safety and maintainability, so keep it limited to app-authored styling only [web:267][web:270].

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_response" not in st.session_state:
    st.session_state.last_response = None


def reset_chat() -> None:
    session_id = st.session_state.session_id
    try:
        requests.delete(
            CLEAR_SESSION_URL.format(session_id=session_id),
            timeout=(5, 20),
        )
    except requests.RequestException:
        pass

    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.last_response = None


def post_message(message: str) -> dict:
    response = requests.post(
        INVOKE_URL,
        json={
            "session_id": st.session_state.session_id,
            "message": message,
        },
        timeout=(5, 30),
    )
    response.raise_for_status()
    return response.json()


def render_appointment_card(title: str, item: dict[str, Any]) -> None:
    doctor = item.get("doctor_name", "Unknown doctor")
    spec = item.get("specialization", "Unknown specialization")
    appt_id = item.get("appointment_id", "N/A")
    date = item.get("date", "N/A")
    time = item.get("time", "N/A")
    status = item.get("status", "N/A")

    st.markdown(
        f"""
        <div class="soft-card">
            <div class="small-muted">{title}</div>
            <h4 style="margin: 0.2rem 0 0.4rem 0;">{doctor}</h4>
            <div><strong>Specialization:</strong> {spec}</div>
            <div><strong>Appointment ID:</strong> {appt_id}</div>
            <div><strong>Date:</strong> {date}</div>
            <div><strong>Time:</strong> {time}</div>
            <div><strong>Status:</strong> {status}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_data_block(data: Any) -> None:
    if data is None:
        return

    if isinstance(data, list):
        if len(data) == 0:
            st.info("No records found.")
            return

        if all(isinstance(item, dict) for item in data):
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)
            return

        st.write(data)
        return

    if isinstance(data, dict):
        if "old_appointment" in data or "new_appointment" in data:
            col1, col2 = st.columns(2)
            with col1:
                if data.get("old_appointment"):
                    render_appointment_card(
                        "Previous appointment", data["old_appointment"]
                    )
            with col2:
                if data.get("new_appointment"):
                    render_appointment_card(
                        "Updated appointment", data["new_appointment"]
                    )
            return

        if "pending_payload" in data:
            st.caption("Pending action details")
            st.json(data["pending_payload"])
            return

        appointment_like_keys = {"appointment_id", "doctor_name", "date", "time"}
        if appointment_like_keys.intersection(data.keys()):
            render_appointment_card("Appointment details", data)
            return

        st.json(data)
        return

    st.write(data)


def render_assistant_message(message: dict[str, Any]) -> None:
    with st.chat_message("assistant"):
        if message.get("awaiting_confirmation"):
            st.markdown(
                '<div class="status-chip">Awaiting confirmation</div>',
                unsafe_allow_html=True,
            )
        elif message.get("missing_fields"):
            st.markdown(
                '<div class="status-chip">More details needed</div>',
                unsafe_allow_html=True,
            )

        st.markdown(message["content"])

        if message.get("data") is not None:
            render_data_block(message["data"])


with st.sidebar:
    st.subheader("Session")
    st.code(st.session_state.session_id)

    if st.button("Start new chat", use_container_width=True):
        reset_chat()
        st.rerun()

    st.divider()

    st.subheader("Quick prompts")
    quick_prompts = [
        "Show me all cardiologists",
        "Show appointments for patient P1001",
        "Book an appointment for patient P3001 with doctor D001 on 2026-04-30 at 10:00",
        "Reschedule appointment A007 for patient P1001 to 2026-05-01 at 11:00",
    ]

    for qp in quick_prompts:
        if st.button(qp, use_container_width=True):
            st.session_state.prefill_prompt = qp

    st.divider()

    if st.session_state.last_response:
        ctx = st.session_state.last_response.get("session_context", {})
        st.subheader("Live context")
        st.json(ctx)

st.markdown(
    """
    <div class="hero">
        <h1>Doctor Appointment Assistant</h1>
        <p>Natural-language booking, cancellation, rescheduling, and appointment queries with session-aware context.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

metric_col1, metric_col2, metric_col3 = st.columns(3)
metric_col1.metric("Session", "Active")
metric_col2.metric("Messages", len(st.session_state.messages))
metric_col3.metric(
    "Pending confirmation",
    (
        "Yes"
        if st.session_state.last_response
        and st.session_state.last_response.get("awaiting_confirmation")
        else "No"
    ),
)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("data") is not None:
            render_data_block(msg["data"])

default_prompt = st.session_state.pop("prefill_prompt", "")
prompt = st.chat_input("Ask about appointments, doctors, or rescheduling...")

if default_prompt and not prompt:
    prompt = default_prompt

if prompt:
    user_msg = {
        "role": "user",
        "content": prompt,
    }
    st.session_state.messages.append(user_msg)

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("Thinking...", expanded=False):
            try:
                result = post_message(prompt)

                assistant_message = result.get(
                    "message", "I couldn't generate a response."
                )
                assistant_msg = {
                    "role": "assistant",
                    "content": assistant_message,
                    "data": result.get("data"),
                    "awaiting_confirmation": result.get("awaiting_confirmation", False),
                    "missing_fields": result.get("missing_fields", []),
                }

                st.session_state.last_response = result
                st.session_state.messages.append(assistant_msg)

                if assistant_msg["awaiting_confirmation"]:
                    st.markdown(
                        '<div class="status-chip">Awaiting confirmation</div>',
                        unsafe_allow_html=True,
                    )
                elif assistant_msg["missing_fields"]:
                    st.markdown(
                        '<div class="status-chip">More details needed</div>',
                        unsafe_allow_html=True,
                    )

                st.markdown(assistant_message)
                render_data_block(assistant_msg["data"])

            except requests.RequestException as e:
                error_message = f"Backend request failed: {str(e)}"
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )
                st.error(error_message)
