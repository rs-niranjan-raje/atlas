"""Run 10 made-up notes through extract() and report first-try passes, tokens and time.

Run: uv run python scripts/try_batch.py
Goal (Module 2 exit check): at least 9 of 10 validate on the first try.
"""

import asyncio
import logging
from functools import partial

from atlas.schemas.stats import CallStats
from atlas.tools.extract import MODEL, ExtractionError, call_gemini, extract

# All made-up. Never paste real customer or personal data here.
INPUTS: list[tuple[str, str]] = [
    (
        "easy: clear notes",
        "Sprint planning, 20 Nov 2026. Present: Asha, Ravi. "
        "Asha will finish the search tests by 27 Nov 2026.",
    ),
    (
        "easy: email with company and place",
        "Hi Ravi, Acme Corp confirmed the demo in Mumbai on 3 Dec 2026. "
        "Please send them the slides by 1 Dec 2026. Thanks, Meera",
    ),
    (
        "easy: several action items",
        "Retro on 18 Nov 2026. Asha to fix the login bug by 22 Nov 2026. "
        "Ravi to update the docs by 25 Nov 2026. Meera to book the room.",
    ),
    (
        "tricky: no dates at all",
        "Quick chat with Asha and Ravi about the new dashboard. Ravi will draft the layout.",
    ),
    (
        "tricky: vague dates",
        "Met Globex Ltd last week. They want a quote by end of month "
        "and a follow-up call sometime next quarter.",
    ),
    (
        "tricky: no action items",
        "Team lunch at the Pune office on 15 Nov 2026. Asha, Ravi and Meera attended. "
        "Nothing decided.",
    ),
    (
        "tricky: action item with no owner",
        "Standup 19 Nov 2026. Someone needs to renew the SSL certificate before 30 Nov 2026.",
    ),
    (
        "tricky: date in another format",
        "Kickoff with Initech on 05/12/2026 (day/month/year) in Bengaluru. "
        "Asha owns the project plan, due 12-12-2026.",
    ),
    (
        "tricky: very short",
        "Call Ravi tomorrow.",
    ),
    (
        "tricky: mixed and noisy",
        "FWD: RE: budget!!! Hi all, Hooli Inc wants 2 quotes. Meera -> send by 2 Dec 2026. "
        "Also ping Asha re: Pune venue. Cheers.",
    ),
]


async def main() -> None:
    print(f"Model: {MODEL}\n")
    first_try = 0
    all_stats: list[CallStats] = []
    for label, text in INPUTS:
        stats: list[CallStats] = []
        generate = partial(call_gemini, on_stats=stats.append)
        try:
            result = await extract(text, generate)
            status = "OK first try" if len(stats) == 1 else f"OK after retry ({len(stats)} calls)"
            if len(stats) == 1:
                first_try += 1
            detail = (
                f"entities={len(result.entities)} dates={len(result.dates)} "
                f"actions={len(result.action_items)}"
            )
        except ExtractionError:
            status, detail = "FAILED", ""
        except Exception as e:  # noqa: BLE001 - e.g. a Gemini 503; keep the batch going
            status, detail = f"ERROR {type(e).__name__}", ""
        all_stats.extend(stats)
        print(f"{label:38} {status:22} {detail}")

    n = len(all_stats)
    print(f"\nFirst-try valid: {first_try}/{len(INPUTS)}  (goal: 9 or more)")
    if n:
        print(
            f"Average per call: tokens_in={sum(s.tokens_in for s in all_stats) / n:.0f} "
            f"tokens_out={sum(s.tokens_out for s in all_stats) / n:.0f} "
            f"seconds={sum(s.seconds for s in all_stats) / n:.2f}  ({n} calls)"
        )


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)  # keep the table clean
    asyncio.run(main())
