import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.appointments import router as appointments_router
from app.api.routes.chat import router as chat_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.graph.builder import build_graph
from app.services.memory_service import MemoryService
from app.services.response_service import ResponseService


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    app.state.graph = build_graph()
    app.state.session_states = {}
    app.state.session_memories = {}
    app.state.memory_service = MemoryService()
    app.state.response_service = ResponseService()
    yield


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(appointments_router, prefix=settings.api_v1_prefix)
app.include_router(chat_router, prefix=settings.api_v1_prefix)


def main() -> None:
    host = "0.0.0.0"
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
    )


if __name__ == "__main__":
    main()
