from typing_extensions import TypedDict

from clima.api.schemas.query import AIResponse


class AgentState(TypedDict):
    question: str
    result: AIResponse | None
