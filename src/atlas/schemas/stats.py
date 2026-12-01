"""Numbers recorded for one model call. Never store the user's text here."""

from pydantic import BaseModel, Field

from atlas.schemas.common import NotBlankStr


class CallStats(BaseModel):
    """What one model call cost: tokens in, tokens out, thinking tokens, seconds."""

    call_type: NotBlankStr
    tokens_in: int = Field(ge=0, strict=True)  # tokens sent to the model
    tokens_out: int = Field(ge=0, strict=True)  # tokens the model wrote
    thinking_tokens: int = Field(ge=0, default=0)  # tokens used for thinking (0 if none)
    seconds: float = Field(ge=0, strict=True)  # how long the call took
    model_version: str | None = None  # which model really answered (None if not reported)
