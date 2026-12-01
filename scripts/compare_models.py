"""Compare models and thinking levels on the same 10 notes (Module 2, lab task 5).

Run: uv run python scripts/compare_models.py
Writes each setup's extracted JSON to scripts/compare_out/ so you can check values by eye.
Prices are per 1M tokens (USD). Check the current Gemini pricing page and edit PRICES.
"""

import asyncio
import logging
import sys
from functools import partial
from pathlib import Path

from google.genai import types
from pydantic import ValidationError
from try_batch import INPUTS  # same folder, so this works when run as a script

from atlas.schemas.extract import ExtractResult
from atlas.schemas.stats import CallStats
from atlas.tools.extract import call_gemini, extract

L = types.ThinkingLevel
# (model, thinking level). None = the model's own default.
SETUPS: list[tuple[str, types.ThinkingLevel | None]] = [
    ("gemini-3.5-flash-lite", L.MINIMAL),
    ("gemini-3.5-flash-lite", L.HIGH),
    ("gemini-3.5-flash", L.MINIMAL),
    ("gemini-3.5-flash", L.HIGH),
]
# model: (input price, output price) per 1M tokens. PLACEHOLDERS - fill from the pricing page.
PRICES: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.5-flash": (1.50, 9.00),
}
OUT = Path(__file__).parent / "compare_out"


async def run_setup(model: str, level: types.ThinkingLevel | None) -> str:
    stats: list[CallStats] = []
    inner = partial(call_gemini, on_stats=stats.append, model=model, thinking_level=level)
    failures: list[str] = []

    async def generate(text: str) -> str:
        # Wrap the call so we can see WHY a reply was a miss (error, or invalid JSON).
        try:
            raw = await inner(text)
        except Exception as e:  # noqa: BLE001
            failures.append(f"{type(e).__name__} {getattr(e, 'code', '')}")
            raise
        try:
            ExtractResult.model_validate_json(raw)
        except ValidationError as e:
            failures.append(f"invalid reply ({e.error_count()} errors): {raw[:120]!r}")
        return raw

    first_try, lines = 0, []
    for label, text in INPUTS:
        before = len(stats)
        try:
            result = await extract(text, generate)
            first_try += len(stats) - before == 1
            lines.append(f"## {label}\n{result.model_dump_json(indent=2)}\n")
        except Exception as e:  # noqa: BLE001 - keep going
            lines.append(f"## {label}\nFAILED: {type(e).__name__}\n")
    OUT.mkdir(exist_ok=True)
    (OUT / f"{model}_{level.value if level else 'default'}.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    n = max(len(stats), 1)
    t_in = sum(s.tokens_in for s in stats) / n
    t_reply = sum(s.tokens_out for s in stats) / n
    t_think = sum(s.thinking_tokens for s in stats) / n
    t_out = t_reply + t_think  # thinking is billed like output
    secs = sum(s.seconds for s in stats) / n
    p_in, p_out = PRICES[model]
    cost = (t_in * p_in + t_out * p_out) / 1_000_000
    versions = sorted({s.model_version or "?" for s in stats})
    name = f"{model} / {level.value if level else 'default'}"
    row = (
        f"{name:38} {first_try:>2}/10  {t_in:7.0f} {t_reply:6.0f} {t_think:6.0f} "
        f"{secs:7.2f}s  ${cost:.6f}"
    )
    answered = f"\n    answered by -> {', '.join(versions)}"
    misses = "".join(f"\n    miss -> {f}" for f in failures)
    return row + answered + misses


async def main() -> None:
    print(f"{'setup':38} valid   tok_in  reply  think    secs  cost/call")
    only = sys.argv[1] if len(sys.argv) > 1 else None  # e.g. gemini-3.5-flash
    for model, level in SETUPS:
        if only and model != only:
            continue
        print(await run_setup(model, level))


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main())
