class ResponseService:
    def format_chat_response(self, graph_result: dict) -> dict:
        tool_result = graph_result.get("tool_result")
        response_message = graph_result.get("response") or "Request processed."

        success = True
        data = None

        if isinstance(tool_result, dict):
            success = tool_result.get("success", True)

            if "appointment" in tool_result:
                data = tool_result["appointment"]
            elif "new_appointment" in tool_result or "old_appointment" in tool_result:
                data = {
                    "old_appointment": tool_result.get("old_appointment"),
                    "new_appointment": tool_result.get("new_appointment"),
                }
            elif "missing_fields" in tool_result:
                data = {"missing_fields": tool_result.get("missing_fields", [])}
            elif "pending_payload" in tool_result:
                data = {
                    "pending_action": tool_result.get("pending_action"),
                    "pending_payload": tool_result.get("pending_payload"),
                }
            else:
                data = tool_result

        elif isinstance(tool_result, list):
            data = tool_result

        return {
            "success": success,
            "message": response_message,
            "action": graph_result.get("action"),
            "awaiting_confirmation": graph_result.get("awaiting_confirmation", False),
            "missing_fields": graph_result.get("missing_fields", []),
            "data": data,
            "session_context": graph_result.get("session_context", {}),
        }
