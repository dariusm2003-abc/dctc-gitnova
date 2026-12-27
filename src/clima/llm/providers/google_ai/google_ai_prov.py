import json
import os
from typing import cast
from uuid import uuid4

from google import genai
from pydantic import BaseModel

from clima.core.settings import Settings
from clima.llm.base import (
    ContentFilteredError,
    EmptyResponseError,
    LLMProvider,
    LLMRequest,
    Messages,
    ResponseTruncatedError,
    ToolCall,
)

settings = Settings()


class GoogleAIProvider(LLMProvider):
    def __init__(
        self,
        api_key: str | None = None,
    ) -> None:

        setting_key = (
            settings.GOOGLE_AI_API_KEY.get_secret_value()
            if settings.GOOGLE_AI_API_KEY
            else None
        )

        key = api_key or os.getenv("GOOGLE_AI_API_KEY") or setting_key

        if not key:
            raise ValueError(
                "No key was provided for the google ai sdk. Please add it to .env or explicitelly provide it"
            )

        client = genai.Client(api_key=key)

        self.client = client

    async def complete(self, request: LLMRequest) -> Messages:
        system_content = [
            msg.content or "" for msg in request.messages if msg.role == "system"
        ]
        system_instruction = (
            "\n\n".join(content for content in system_content if content) or None
        )

        call_names: dict[str, str] = {}
        for message in request.messages:
            if message.role == "assistant":
                for call in message.tool_call:
                    call_names[call.tool_call_id] = call.name

        contents: list[genai.types.Content] = []
        for message in request.messages:
            if message.role == "system":
                continue

            if message.role == "user":
                contents.append(
                    genai.types.Content(
                        role="user",
                        parts=[genai.types.Part(text=message.content or "")],
                    )
                )
            elif message.role == "assistant":
                parts: list[genai.types.Part] = []
                if message.content:
                    parts.append(genai.types.Part(text=message.content))
                for call in message.tool_call:
                    parts.append(
                        genai.types.Part(
                            function_call=genai.types.FunctionCall(
                                id=call.tool_call_id,
                                name=call.name,
                                args=call.args,
                            ),
                            thought_signature=call.thought_signature,
                        )
                    )
                if parts:
                    contents.append(genai.types.Content(role="model", parts=parts))
            elif message.role == "tool":
                name = call_names.get(message.tool_call_id or "", "")
                try:
                    response_payload = json.loads(message.content or "{}")
                except json.JSONDecodeError:
                    response_payload = {"result": message.content or ""}
                if not isinstance(response_payload, dict):
                    response_payload = {"result": response_payload}
                contents.append(
                    genai.types.Content(
                        role="user",
                        parts=[
                            genai.types.Part(
                                function_response=genai.types.FunctionResponse(
                                    id=message.tool_call_id,
                                    name=name,
                                    response=response_payload,
                                )
                            )
                        ],
                    )
                )

        try:
            response = await self.client.aio.models.generate_content(
                model=request.model,
                contents=contents,
                config=genai.types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=request.max_tokens,
                    tools=[
                        genai.types.Tool(
                            function_declarations=[
                                genai.types.FunctionDeclaration(
                                    name=tool.name,
                                    description=tool.description,
                                    parameters=cast(
                                        genai.types.Schema, tool.parameters
                                    ),
                                )
                                for tool in request.tools
                            ]
                        )
                    ]
                    if request.tools
                    else None,
                    automatic_function_calling=genai.types.AutomaticFunctionCallingConfig(
                        disable=True,
                    ),
                ),
            )
        except Exception:
            print(
                f"Gemini request failed. Model={request.model}, User_message={request.messages}"
            )
            raise

        if not response.candidates:
            raise EmptyResponseError("No candidates returned")

        candidate = response.candidates[0]

        if candidate.finish_reason == genai.types.FinishReason.MAX_TOKENS:
            raise ResponseTruncatedError("Hit token limit")
        if candidate.finish_reason == genai.types.FinishReason.SAFETY:
            raise ContentFilteredError("Blocked by content filter")
        if candidate.finish_reason == genai.types.FinishReason.MALFORMED_FUNCTION_CALL:
            raise ValueError(f"Malformed tool call: {candidate!r}")

        text_parts: list[str] = []
        tool_calls: list[ToolCall] = []
        if candidate.content:
            for part in candidate.content.parts or []:
                part_text = getattr(part, "text", None)
                if part_text and not getattr(part, "thought", False):
                    text_parts.append(part_text)
                function_call = getattr(part, "function_call", None)
                if function_call is not None:
                    tool_calls.append(
                        ToolCall(
                            id=f"call_{uuid4().hex}",
                            name=function_call.name,
                            args=dict(function_call.args or {}),
                            thought_signature=getattr(part, "thought_signature", None),
                        )
                    )

        content = "".join(text_parts) or None
        if content is None and not tool_calls:
            raise EmptyResponseError(
                f"No content; finish_reason={candidate.finish_reason}"
            )

        return Messages(
            role="assistant",
            content=content,
            tool_call=tuple(tool_calls),
        )

    async def generate[T: BaseModel](
        self, request: LLMRequest, output_type: type[T]
    ) -> T:

        user_content = [msg.content for msg in request.messages if msg.role == "user"]
        system_content = [
            msg.content for msg in request.messages if msg.role == "system"
        ]

        response = await self.client.aio.models.generate_content(
            model=request.model,
            contents=user_content,
            config=genai.types.GenerateContentConfig(
                system_instruction=system_content,
                max_output_tokens=request.max_tokens,
                tools=[
                    genai.types.Tool(
                        function_declarations=[
                            genai.types.FunctionDeclaration(**tool.model_dump())
                            for tool in request.tools
                        ],
                        code_execution=genai.types.ToolCodeExecution(),
                    )
                ]
                if request.tools is not None
                else None,
                response_mime_type="application/json",
                response_schema=request.response_schema,
                automatic_function_calling=genai.types.AutomaticFunctionCallingConfig(
                    maximum_remote_calls=request.max_tool_choice
                ),
            ),
        )

        if not response.candidates:
            raise EmptyResponseError("No candidates returned")
        candidate = response.candidates[0]
        reason = candidate.finish_reason

        if reason == genai.types.FinishReason.MAX_TOKENS:
            raise ResponseTruncatedError("Hit token limit")
        if reason == genai.types.FinishReason.SAFETY:
            raise ContentFilteredError("Blocked by content filter")
        if not candidate.content or not candidate.content.parts:
            raise EmptyResponseError(f"finish_reason={reason}")

        text = "".join(
            p.text for p in candidate.content.parts if p.text and not p.thought
        )

        return output_type.model_validate_json(text)
