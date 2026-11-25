"""See the validation retry live. The first reply is made bad on purpose.

Run: uv run python scripts/try_retry.py
Expect "Model calls: 2" (1 fake bad reply + 1 real call that fixes it).
"""

import asyncio
import logging
from functools import partial

from atlas.schemas.stats import CallStats
from atlas.tools.extract import call_gemini, extract

# Made-up note. Never paste real customer or personal data here.
SAMPLE = """Sprint planning, 20 Nov 2026.
Present: Asha and Ravi from the Pune team.
Asha will finish the search tests by 27 Nov 2026."""

BAD_REPLY = '{"title": ""}'  # fails validation: blank title, missing fields


async def main() -> None:
    all_stats: list[CallStats] = []
    real_call = partial(call_gemini, on_stats=all_stats.append)
    calls = 0

    async def flaky_generate(text: str) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            return BAD_REPLY  # pretend the model got it wrong
        return await real_call(text)  # the retry prompt goes to the real model

    result = await extract(SAMPLE, flaky_generate)
    print(f"Model calls: {calls}")
    print(f"Real calls with stats: {len(all_stats)}")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
