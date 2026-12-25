import inspect
from collections.abc import Callable
from datetime import date, datetime
from typing import Any, get_type_hints

from clima.llm.base import ToolSpec
from clima.tools.registry import registry_tool

_JSON_TYPES: dict[type, dict[str, str]] = {
    str: {"type": "string"},
    int: {"type": "integer"},
    float: {"type": "number"},
    bool: {"type": "boolean"},
    date: {"type": "string", "format": "date"},
    datetime: {"type": "string", "format": "date-time"},
}


def _build_parameters_schema(func: Callable) -> dict[str, Any]:
    sig = inspect.signature(func)
    hints = get_type_hints(func)
    properties: dict[str, dict[str, str]] = {}
    required: list[str] = []

    for param_name, param in sig.parameters.items():
        if param_name in {"self", "cls"}:
            continue
        annotation = hints.get(param_name, str)
        properties[param_name] = dict(
            _JSON_TYPES.get(annotation, {"type": "string"})
        )
        if param.default is inspect.Parameter.empty:
            required.append(param_name)

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        schema["required"] = required
    return schema


def tool(func: Callable) -> Callable:
    spec = ToolSpec(
        name=func.__name__,
        description=(func.__doc__ or "").strip(),
        parameters=_build_parameters_schema(func),
    )
    registry_tool(spec, func)
    return func