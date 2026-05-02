from copy import deepcopy


class MemoryService:
    def get_or_create_session(self, sessions: dict, session_id: str) -> dict:
        if session_id not in sessions or not isinstance(sessions[session_id], dict):
            sessions[session_id] = {}

        session = sessions[session_id]

        if "history" not in session or not isinstance(session["history"], list):
            session["history"] = []

        if "context" not in session or not isinstance(session["context"], dict):
            session["context"] = {
                "patient_id": None,
                "doctor_id": None,
                "appointment_id": None,
                "specialization": None,
                "date": None,
                "time": None,
                "new_date": None,
                "new_time": None,
                "last_action": None,
                "last_operation": None,
            }

        return session

    def append_history(self, session_memory: dict, role: str, message: str) -> None:
        session_memory["history"].append({"role": role, "message": message})
        session_memory["history"] = session_memory["history"][-10:]

    def update_context_from_payload(
        self,
        session_memory: dict,
        action: str | None,
        payload: dict,
    ) -> None:
        context = session_memory["context"]

        for key in [
            "patient_id",
            "doctor_id",
            "appointment_id",
            "specialization",
            "date",
            "time",
            "new_date",
            "new_time",
        ]:
            if payload.get(key):
                context[key] = payload[key]

        if action:
            context["last_action"] = action
        if payload.get("operation"):
            context["last_operation"] = payload["operation"]

    def merge_context_into_payload(self, payload: dict, context: dict) -> dict:
        merged = deepcopy(payload)
        for key, value in context.items():
            if key in merged and not merged.get(key) and value:
                merged[key] = value
        return merged

    def get_history_text(self, session_memory: dict) -> str:
        lines = []
        for item in session_memory.get("history", []):
            lines.append(f"{item['role']}: {item['message']}")
        return "\n".join(lines)

    def get_context(self, session_memory: dict) -> dict:
        return session_memory.get("context", {})
