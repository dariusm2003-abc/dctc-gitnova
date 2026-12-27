from clima.llm.base import PROVIDER, LLMRequest, Messages
from clima.llm.choose_llm import choose_llm
from clima.llm.prompts.weather_agent_prompt import AME_SYSTEM_PROMPT
from clima.runtime.run_tools import run_with_tools
from clima.tools import load_tools
from clima.tools.registry import get_tool_spec
from clima.workflows.state import AgentState
from clima.api.schemas.query import AIResponse, ToolName, _is_tool_name
from datetime import date


async def ame(state: AgentState) -> dict:
    load_tools()

    provider: PROVIDER = "google_ai"

    request = LLMRequest(
        model="gemini-3.5-flash-lite",
        messages=(
            Messages(
                role="system",
                content=AME_SYSTEM_PROMPT,
            ),
            Messages(role="user", content=state["question"]),
        ),
        max_tokens=4096,
        tools=tuple(get_tool_spec()),
        tool_choice="auto",
        max_tool_choice=64,
    )

    llm = choose_llm(provider=provider)

    response, executed_calls = await run_with_tools(
        llm=llm,
        request=request,
    )

    tool_used: list[ToolName] = []
    for name in dict.fromkeys(call.name for call in executed_calls):
        if _is_tool_name(name):
            tool_used.append(name)
        else:
            raise ValueError(f"Unknown tool name: {name}")
        
    start_date = [
        str(call.args["start_date"])
        for call in executed_calls
        if call.args.get("start_date")
    ]

    end_date = [
        str(call.args["end_date"])
        for call in executed_calls
        if call.args.get("end_date")
    ]

    return {
        "result": AIResponse(
            answer=response.content or "",
            start_date=date.fromisoformat(min(start_date)) if start_date else None,
            end_date=date.fromisoformat(max(end_date)) if end_date else None,
            tools_used=tool_used
        )
        }
