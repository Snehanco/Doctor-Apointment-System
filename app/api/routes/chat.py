from fastapi import APIRouter, Request

from app.schemas.chat import GraphRequest, UserMessageRequest

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/graph-test")
def graph_test(payload: GraphRequest, request: Request):
    graph = request.app.state.graph

    result = graph.invoke(
        {
            "user_message": None,
            "action": payload.action,
            "payload": payload.payload,
            "tool_result": None,
            "response": None,
        }
    )

    return {
        "success": True,
        "data": result,
    }


@router.post("/invoke")
def invoke_graph(payload: UserMessageRequest, request: Request):
    graph = request.app.state.graph

    result = graph.invoke(
        {
            "user_message": payload.message,
            "action": None,
            "payload": {},
            "tool_result": None,
            "response": None,
        }
    )

    return {
        "success": True,
        "data": result,
    }
