from typing import Any

from pydantic import BaseModel


def transform_resp_schema[T: BaseModel](
    resp_schema: BaseModel | dict[str, Any] | type[BaseModel] | type[T],
) -> dict[str, Any]:

    if isinstance(resp_schema, BaseModel):
        resp_schema = type(resp_schema).model_json_schema()

    elif isinstance(resp_schema, type) and issubclass(resp_schema, BaseModel):
        resp_schema = resp_schema.model_json_schema()

    return {
        "type": "json_schema",
        "json_schema": {
            "name": "response",
            "strict": True,
            "schema": resp_schema,
        },
    }
