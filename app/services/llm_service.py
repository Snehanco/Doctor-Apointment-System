from langchain_groq import ChatGroq

from app.core.config import settings
from app.schemas.routing import SupervisorDecision


class LLMService:
    def __init__(self) -> None:
        self.model = ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0,
        )

    def get_supervisor_chain(self):
        return self.model.with_structured_output(SupervisorDecision)
