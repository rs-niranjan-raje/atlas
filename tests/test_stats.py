import pytest
from pydantic import ValidationError

from atlas.schemas.stats import CallStats


def test_valid_stats_build():
    stats = CallStats(
        call_type="extract", tokens_in=120, tokens_out=45, thinking_tokens=10, seconds=1.8
    )
    assert stats.call_type == "extract"
    assert stats.tokens_in == 120
    assert stats.seconds == 1.8


def test_thinking_tokens_defaults_to_zero():
    stats = CallStats(call_type="extract", tokens_in=1, tokens_out=2, seconds=0.5)
    assert stats.thinking_tokens == 0


@pytest.mark.parametrize("field", ["tokens_in", "tokens_out", "thinking_tokens", "seconds"])
def test_negative_numbers_are_rejected(field):
    values = {"call_type": "extract", "tokens_in": 1, "tokens_out": 2, "seconds": 0.5}
    values[field] = -1
    with pytest.raises(ValidationError):
        CallStats(**values)


def test_blank_call_type_is_rejected():
    with pytest.raises(ValidationError):
        CallStats(call_type="  ", tokens_in=1, tokens_out=2, seconds=0.5)
