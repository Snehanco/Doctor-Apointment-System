from fastapi import APIRouter, Request

from app.schemas.api_response import ChatResponse
from app.schemas.chat import GraphRequest, UserMessageRequest

router = APIRouter(prefix="/chat", tags=["chat"])


def empty_state(session_id: str, message: str = "") -> dict:
    return {
        "session_id": session_id,
        "user_message": message,
        "action": None,
        "payload": {},
        "tool_result": None,
        "response": None,
        "missing_fields": [],
        "awaiting_confirmation": False,
        "pending_action": None,
        "pending_payload": {},
        "confirmed": None,
        "next_step": None,
        "session_context": {},
        "chat_history": [],
    }


@router.post("/graph-test")
def graph_test(payload: GraphRequest, request: Request):
    graph = request.app.state.graph

    result = graph.invoke(
        {
            "session_id": "debug-session",
            "user_message": None,
            "action": payload.action,
            "payload": payload.payload,
            "tool_result": None,
            "response": None,
            "missing_fields": [],
            "awaiting_confirmation": False,
            "pending_action": None,
            "pending_payload": {},
            "confirmed": True,
            "next_step": None,
            "session_context": {},
            "chat_history": [],
        }
    )

    return {
        "success": True,
        "data": result,
    }


@router.post("/invoke")
def invoke_graph(payload: UserMessageRequest, request: Request):
    graph = request.app.state.graph
    session_states = request.app.state.session_states
    session_memories = request.app.state.session_memories
    memory_service = request.app.state.memory_service
    response_service = request.app.state.response_service

    session_memory = memory_service.get_or_create_session(
        session_memories,
        payload.session_id,
    )
    memory_service.append_history(session_memory, "user", payload.message)

    previous_state = session_states.get(
        payload.session_id,
        empty_state(payload.session_id),
    )

    graph_input = {
        **previous_state,
        "session_id": payload.session_id,
        "user_message": payload.message,
        "tool_result": None,
        "response": None,
        "missing_fields": [],
        "next_step": None,
        "session_context": session_memory["context"],
        "chat_history": session_memory["history"],
    }

    result = graph.invoke(graph_input)

    memory_service.update_context_from_payload(
        session_memory,
        result.get("action"),
        result.get("payload", {}),
    )

    if result.get("tool_result"):
        tool_result = result["tool_result"]
        if isinstance(tool_result, dict):
            if tool_result.get("appointment"):
                memory_service.update_context_from_payload(
                    session_memory,
                    result.get("action"),
                    tool_result["appointment"],
                )
            if tool_result.get("new_appointment"):
                memory_service.update_context_from_payload(
                    session_memory,
                    result.get("action"),
                    tool_result["new_appointment"],
                )

    if result.get("response"):
        memory_service.append_history(session_memory, "assistant", result["response"])

    result["session_context"] = session_memory["context"]
    result["chat_history"] = session_memory["history"]

    session_states[payload.session_id] = result

    formatted = response_service.format_chat_response(result)
    return ChatResponse(**formatted)


@router.get("/session/{session_id}")
def get_session_memory(session_id: str, request: Request):
    session_memories = request.app.state.session_memories
    memory_service = request.app.state.memory_service
    session_memory = memory_service.get_or_create_session(session_memories, session_id)

    return {
        "success": True,
        "data": session_memory,
    }


@router.delete("/session/{session_id}")
def clear_session(session_id: str, request: Request):
    request.app.state.session_states.pop(session_id, None)
    request.app.state.session_memories.pop(session_id, None)

    return {
        "success": True,
        "message": f"Session {session_id} cleared.",
    }
