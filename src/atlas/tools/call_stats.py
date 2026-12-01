"""Build CallStats from a Gemini response. Only numbers are used, never the user's text."""

from typing import Any

from atlas.schemas.stats import CallStats


def build_call_stats(call_type: str, response: Any, seconds: float) -> CallStats:
    """Build CallStats from a Gemini response. Only numbers are used, never the user's text.

    Any count can be None (for example no thinking), and the whole usage object can be
    missing. Both become 0 so that a missing number never breaks the call.
    """
    usage = getattr(response, "usage_metadata", None)
    return CallStats(
        call_type=call_type,
        tokens_in=getattr(usage, "prompt_token_count", None) or 0,
        tokens_out=getattr(usage, "candidates_token_count", None) or 0,
        thinking_tokens=getattr(usage, "thoughts_token_count", None) or 0,
        seconds=seconds,
        model_version=getattr(response, "model_version", None),
    )
