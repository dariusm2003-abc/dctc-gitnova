from clima.llm.base import LLMRequest, Messages, ToolCall
from clima.llm.providers.google_ai.google_ai_prov import GoogleAIProvider
from clima.llm.providers.openai.openai_prov import OpenAIProvider
from clima.runtime.tool_executor import execute_tool


async def run_with_tools(
    llm: GoogleAIProvider | OpenAIProvider,
    request: LLMRequest
) -> tuple[Messages, tuple[ToolCall, ...]]:
    
    messages = list(request.messages)
    executed_calls: list[ToolCall] = []

    total_calls = 0
    max_calls = (
        64
        if request.max_tool_choice is None
        else request.max_tool_choice
    )

    while True:

        current_request = request.model_copy(
            update={"messages": tuple(messages)}
        )

        response = await llm.complete(current_request)
        messages.append(response)

        if not response.tool_call:
            return response, tuple(executed_calls)

        total_calls += len(response.tool_call)

        if total_calls > max_calls:
            raise RuntimeError(
                "Maximum tool call limit exceeded"
            )

        for call in response.tool_call:
            result = await execute_tool(call=call)
            executed_calls.append(call)
            messages.append(result)

