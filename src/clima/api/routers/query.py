from fastapi import APIRouter, HTTPException

from clima.api.schemas.query import AIResponse, HumanRequest
from clima.workflows.graph import build_graph
from clima.workflows.state import AgentState


router = APIRouter(prefix="/query", tags=["Query"])
graph = build_graph()


@router.post("", response_model=AIResponse)
async def ask_question(payload: HumanRequest) -> AIResponse:

    initial_state: AgentState = {
        "question": payload.question,
        "result": None,
    }

    result = await graph.ainvoke(initial_state)

    response = result["result"]
    if response is None:
        raise HTTPException(
            status_code=500, detail="Agent returned no response"
        )

    return response