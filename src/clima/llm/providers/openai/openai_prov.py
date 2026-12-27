import json
import os
from typing import cast

from openai import AsyncOpenAI, omit
from openai.types import ChatModel
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionToolChoiceOptionParam,
    ChatCompletionToolUnionParam,
)
from openai.types.shared_params import ResponseFormatJSONSchema
from pydantic import BaseModel

from clima.core.settings import Settings
from clima.llm.base import (
    ContentFilteredError,
    EmptyResponseError,
    LLMProvider,
    LLMRequest,
    Messages,
    ModelRefusedError,
    ResponseTruncatedError,
    ToolCall,
)
from clima.llm.providers.openai.openai_resp_schema_json import transform_resp_schema

settings = Settings()


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str | None = None) -> None:

        setting_key = (
            settings.OPENAI_API_KEY.get_secret_value()
            if settings.OPENAI_API_KEY
            else None
        )
        key = api_key or os.getenv("OPENAI_API_KEY") or setting_key

        if not key:
            raise ValueError(
                "Openai can't find your api key, please provide it by adding it to the env, or explicitely add it."
            )

        client = AsyncOpenAI(api_key=key.strip())
        self.client = client

    async def complete(self, request: LLMRequest) -> Messages:
        api_messages: list[ChatCompletionMessageParam] = []
        for message in request.messages:
            if message.role == "tool":
                api_messages.append(
                    cast(
                        ChatCompletionMessageParam,
                        {
                            "role": "tool",
                            "tool_call_id": message.tool_call_id,
                            "content": message.content or "",
                        },
                    )
                )
            elif message.tool_call:
                api_messages.append(
                    cast(
                        ChatCompletionMessageParam,
                        {
                            "role": "assistant",
                            "content": message.content,
                            "tool_calls": [
                                {
                                    "id": call.tool_call_id,
                                    "type": "function",
                                    "function": {
                                        "name": call.name,
                                        "arguments": json.dumps(call.args),
                                    },
                                }
                                for call in message.tool_call
                            ],
                        },
                    )
                )
            else:
                api_messages.append(
                    cast(
                        ChatCompletionMessageParam,
                        {
                            "role": message.role,
                            "content": message.content or "",
                        },
                    )
                )

        response = await self.client.chat.completions.create(
            model=cast(ChatModel, request.model),
            messages=api_messages,
            max_tokens=request.max_tokens if request.max_tokens is not None else omit,
            tools=[
                cast(
                    ChatCompletionToolUnionParam,
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": tool.parameters,
                        },
                    },
                )
                for tool in request.tools
            ]
            if request.tools is not None
            else omit,
            tool_choice=cast(ChatCompletionToolChoiceOptionParam, request.tool_choice)
            if request.tool_choice is not None
            else omit,
        )

        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise ResponseTruncatedError(f"Hit token limit; usage={response.usage}")
        if choice.finish_reason == "content_filter":
            raise ContentFilteredError("Blocked by content filter")
        if choice.message.refusal:
            raise ModelRefusedError(choice.message.refusal)

        tool_calls = tuple(
            ToolCall(
                id=call.id,
                name=function_call.name,
                args=json.loads(function_call.arguments or "{}"),
            )
            for call in (choice.message.tool_calls or ())
            if (function_call := getattr(call, "function", None)) is not None
        )
        if not tool_calls and choice.message.content is None:
            raise EmptyResponseError(
                f"No content; finish_reason={choice.finish_reason}"
            )

        return Messages(
            role="assistant",
            content=choice.message.content,
            tool_call=tool_calls,
        )

    async def generate[T: BaseModel](
        self, request: LLMRequest, output_type: type[T]
    ) -> T:

        system_instruction = next(
            (msg.content or "" for msg in request.messages if msg.role == "system"),
            "",
        )

        response = await self.client.chat.completions.create(
            model=cast(ChatModel, request.model),
            messages=[
                cast(
                    ChatCompletionMessageParam,
                    {"role": "system", "content": system_instruction},
                ),
                *[
                    cast(
                        ChatCompletionMessageParam,
                        {"role": msg.role, "content": msg.content or ""},
                    )
                    for msg in request.messages
                ],
            ],
            max_tokens=request.max_tokens if request.max_tokens is not None else omit,
            tools=[
                cast(
                    ChatCompletionToolUnionParam,
                    {
                        "name": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": tool.parameters,
                        },
                    },
                )
                for tool in request.tools
            ]
            if request.tools is not None
            else omit,
            tool_choice=cast(ChatCompletionToolChoiceOptionParam, request.tool_choice)
            if request.tool_choice is not None
            else omit,
            response_format=cast(
                ResponseFormatJSONSchema,
                transform_resp_schema(resp_schema=request.response_schema),
            )
            if request.response_schema is not None
            else omit,
        )

        choice = response.choices[0]

        if choice.finish_reason == "length":
            raise ResponseTruncatedError(f"Hit token limit; usage={response.usage}")
        if choice.finish_reason == "content_filter":
            raise ContentFilteredError("Blocked by content filter")
        if choice.message.refusal:
            raise ModelRefusedError(choice.message.refusal)
        if choice.message.content is None:
            raise EmptyResponseError(
                f"No content; finish_reason={choice.finish_reason}"
            )

        return output_type.model_validate_json(choice.message.content)
