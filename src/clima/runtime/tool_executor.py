import inspect
import json
from datetime import date, datetime
from typing import get_type_hints

from pydantic import BaseModel

from clima.llm.base import Messages, ToolCall
from clima.tools.registry import get_tool


async def execute_tool(call: ToolCall):

    func = get_tool(name=call.name)

    if func is None:
        raise ValueError(f"Unknown tool: {call.name}")

    hints = get_type_hints(func)
    args = dict(call.args)
    for name, value in args.items():
        if not isinstance(value, str):
            continue
        annotation = hints.get(name)
        if annotation is date:
            args[name] = date.fromisoformat(value)
        elif annotation is datetime:
            args[name] = datetime.fromisoformat(value)

    result = func(**args)

    if inspect.isawaitable(result):
        result = await result

    if isinstance(result, BaseModel):
        result = result.model_dump(mode="json")

    content = json.dumps(result, default=str)

    return Messages.tool(
        call=call,
        content=content
    )

