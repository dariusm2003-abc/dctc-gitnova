from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

ROLES = Literal["user", "system", "assistant", "tool"]
PROVIDER = Literal["openai", "google_ai"]
TOOL_CHOICE = Literal["auto", "required", "none"]

class ToolSpec(BaseModel):
    name: str
    description: str | None = None
    parameters: dict[str, Any]

class ToolCall(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    tool_call_id: str = Field(..., alias="id")
    name: str
    args: dict[str, Any]
    thought_signature: bytes | None = None

class Messages(BaseModel):
    role: ROLES
    content: str | None = None
    tool_call_id: str | None = None
    tool_call: tuple[ToolCall, ...] = ()

    @model_validator(mode="after")
    def validate_message(self) -> "Messages":
        
        if self.role == "tool":
            if not self.tool_call_id:
                raise ValueError(
                    "Tool messages require a tool_call_id"
                )
            if self.content is None:
                raise ValueError(
                    "Tool messages require content"
                )

        elif self.tool_call_id is not None:
            raise ValueError(
                "Only tool messages can have tool_call_id"
            )

        if self.role != "assistant" and self.tool_call:
            raise ValueError(
                "Only assistant messages can have `tool_call`"
            )
        return self

    @classmethod
    def tool(cls, call: ToolCall, content: str) -> "Messages":
        return cls(
            role="tool",
            tool_call_id=call.tool_call_id,
            content=content,
        )


class LLMRequest(BaseModel):
    model: str
    messages: tuple[Messages, ...] = ()
    max_tokens: int | None = None
    tools: tuple[ToolSpec, ...] | None = None
    tool_choice: TOOL_CHOICE | dict[str, Any] | None = None
    max_tool_choice: int | None = Field(default=None, ge=0, le=8)
    response_schema: BaseModel | dict[str, Any] | type[BaseModel] | None = None


class LLMError(Exception): ...

class ResponseTruncatedError(LLMError): ...
class ContentFilteredError(LLMError): ...
class ModelRefusedError(LLMError):
    def __init__(self, refusal: str):
        super().__init__(refusal)
        self.refusal = refusal
class EmptyResponseError(LLMError): ...

class ModelResponse(BaseModel):
    model_message: str
    reason_of_model: str

class LLMProvider(Protocol):

    async def complete(
        self,
        request: LLMRequest
    ) -> Messages:
        ...

    async def generate[T: BaseModel](
        self,
        request: LLMRequest,
        output_type: type[T],
    ) -> T:
        ...

   
