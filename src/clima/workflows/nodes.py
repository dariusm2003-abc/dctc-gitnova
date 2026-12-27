from clima.llm.base import LLMRequest, Messages
from clima.llm.choose_llm import choose_llm
from clima.llm.prompts.weather_agent_prompt import AME_SYSTEM_PROMPT
from clima.runtime.run_tools import run_with_tools
from clima.tools.registry import get_tool_spec
from clima.workflows.state import AgentState


async def weather_agent(state: AgentState) -> dict:
    llm = choose_llm(provider="google_ai")

    request = LLMRequest(
        model="gemini-3.5-flash-lite",
        messages=(
            Messages(
                role="system",
                content=AME_SYSTEM_PROMPT,
            ),
            Messages(role="user", content=state["question"]),
        ),
        max_tokens=2048,
        tools=tuple(get_tool_spec()),
        tool_choice="auto",
        max_tool_choice=64,
    )

    response, _ = await run_with_tools(llm=llm, request=request)

    return {"result": response.content}
