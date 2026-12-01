import asyncio
import logging
from types import SimpleNamespace

from atlas.tools.call_stats import build_call_stats
from atlas.tools.extract import call_gemini


def fake_response(usage, text='{"title": "Note"}'):
    return SimpleNamespace(text=text, usage_metadata=usage)


def fake_client(response):
    async def generate_content(**kwargs):
        return response

    return SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    )


def test_counts_are_read_from_usage_metadata():
    usage = SimpleNamespace(
        prompt_token_count=100, candidates_token_count=40, thoughts_token_count=7
    )
    stats = build_call_stats("extract", fake_response(usage), 1.5)
    assert (stats.tokens_in, stats.tokens_out, stats.thinking_tokens) == (100, 40, 7)
    assert stats.call_type == "extract"
    assert stats.seconds == 1.5


def test_model_version_is_read_from_the_response():
    response = SimpleNamespace(text="x", usage_metadata=None, model_version="gemini-3.6-flash")
    assert build_call_stats("extract", response, 0.1).model_version == "gemini-3.6-flash"


def test_missing_model_version_is_none():
    assert build_call_stats("extract", fake_response(None), 0.1).model_version is None


def test_none_counts_become_zero():
    usage = SimpleNamespace(
        prompt_token_count=100, candidates_token_count=None, thoughts_token_count=None
    )
    stats = build_call_stats("extract", fake_response(usage), 0.5)
    assert (stats.tokens_in, stats.tokens_out, stats.thinking_tokens) == (100, 0, 0)


def test_missing_usage_metadata_gives_all_zeros():
    for response in (fake_response(None), SimpleNamespace(text="x")):
        stats = build_call_stats("extract", response, 0.5)
        assert (stats.tokens_in, stats.tokens_out, stats.thinking_tokens) == (0, 0, 0)


def test_call_gemini_reports_stats_through_the_callback():
    usage = SimpleNamespace(
        prompt_token_count=10, candidates_token_count=5, thoughts_token_count=None
    )
    collected = []
    asyncio.run(call_gemini("some email", fake_client(fake_response(usage)), collected.append))
    assert len(collected) == 1
    assert collected[0].tokens_in == 10
    assert collected[0].call_type == "extract"


def test_logged_stats_contain_numbers_but_not_the_users_text(caplog):
    usage = SimpleNamespace(
        prompt_token_count=10, candidates_token_count=5, thoughts_token_count=None
    )
    with caplog.at_level(logging.INFO, logger="atlas.tools.extract"):
        asyncio.run(call_gemini("secret meeting note", fake_client(fake_response(usage))))
    assert "tokens_in=10" in caplog.text
    assert "secret meeting note" not in caplog.text
