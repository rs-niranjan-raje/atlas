"""Try extract() against the real Gemini API. Run: uv run python scripts/try_extract.py"""

import asyncio
import logging
from functools import partial

from atlas.schemas.stats import CallStats
from atlas.tools.extract import MODEL, call_gemini, extract

# Made-up note. Never paste real customer or personal data here.
SAMPLE = """Sprint planning, 20 Nov 2026.
Present: Asha, Ravi, and Meera from the Pune team.
Asha will finish the search tests by 27 Nov 2026.
Ravi to ask Acme Corp for the API quota increase, no date set.
Next review meeting on 4 Dec 2026."""


async def main() -> None:
    all_stats: list[CallStats] = []
    generate = partial(call_gemini, on_stats=all_stats.append)  # collect the stats of each call
    result = await extract(SAMPLE, generate)
    print(f"Model: {MODEL}")
    for stats in all_stats:
        print(
            f"{stats.call_type}: in={stats.tokens_in} out={stats.tokens_out} "
            f"thinking={stats.thinking_tokens} time={stats.seconds:.1f}s"
        )
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
