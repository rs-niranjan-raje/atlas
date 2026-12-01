# Learning log

One entry per module: what I built, what broke, what I learned, and where an AI assistant
helped or got things wrong.

## Module 0: Setup

- **Built:**
  - The Atlas repo, pushed to GitHub (first commit `5d17262`), with Python 3.12 managed by uv.
  - `scripts/check_gemini.py`: checks the Gemini key works without printing it.
  - Ran the `deep-search` sample from `D:\adk-samples` in `adk web`. It stands in for the missing "team's agent project".
- **Broke:**
  - uv failed with a certificate error on the company network. `UV_SYSTEM_CERTS=1` fixed it.
  - Full deep-search runs hit a 429 quota error on the free-tier key.
  - The sample forced Google Cloud login. I patched `app/__init__.py` in the sample clone (not in Atlas) to use the API key.
- **Learned:**
  - Two meanings of "model": the AI model (Gemini) vs a data model (Pydantic class).
  - An agent = model + instructions + tools.
  - Tool calling: the model only asks for the call. Our code validates and runs it.
  - The key lives in `.env`, which is git-ignored, and is never printed or committed.
- **AI assistant:** no mistakes logged for this module.

## Module 1: Python essentials

- **Built:**
  - Pydantic schemas: `Document`, `SearchQuery`, `SearchResult`, with a reusable `NotBlankStr` type.
  - `fetch_page`: async httpx download, 3 attempts, waits 1s then 2s. Retries timeouts, connect errors and 5xx. A 4xx fails at once.
  - `scripts/gather_demo.py`: 3 calls one by one took 3.0s, with `asyncio.gather` 1.0s.
  - 21 tests, 97% coverage on `schemas/` and `tools/`.
- **Broke:**
  - Used a name before defining it (ruff F821).
  - Two score tests expected an error for 0.0 and 1.0, but those values are valid. I changed them to assert they are accepted.
  - One test sent two bad values at once, so it could pass for the wrong reason. Now one rule per test.
- **Learned:**
  - A param or field is optional only if it has a default. `| None` and `Field(min_length=...)` do not make it optional.
  - `await` runs steps in order. `gather` overlaps the waits.
  - Mock the HTTP layer with `httpx.MockTransport`, and skip real sleeps by patching `asyncio.sleep`.
  - Coverage shows which lines no test runs. It does not show that the tests are good.
- **AI assistant:** see `AI_MISTAKES.md`.

## Module 2: LLM fundamentals, cost and model choice

- **Built:**
  - `extract()`: free text to a validated `ExtractResult`, with one retry that feeds the validation error back to the model.
  - `get_weather` tool (Open-Meteo) with validated args, called through our own manual tool loop.
  - `CallStats` and logging: tokens in, tokens out, thinking tokens and seconds per call (numbers only, never the text).
  - `with_backoff`: retries 429 and 503 after 1s, 2s, 4s. Other errors fail at once.
  - `scripts/try_batch.py` (10 made-up notes) and `scripts/compare_models.py`. 67 tests.
- **Broke:**
  - 6 of 10 batch calls got a Gemini 503. Backoff fixed it (10/10 after).
  - The average latency (5.61s) included backoff waits. I now reset the timer on every attempt (1.21s).
  - The batch failed with a certificate error on the company network. `truststore.inject_into_ssl()` makes Python trust the Windows certificate store.
  - Flash hit its free-tier limit of 20 requests per day during the comparison, so its numbers are not reliable.
  - Backoff of 1s, 2s, 4s cannot fix a per-day quota (the error said to retry in about 25 minutes). It only helps with short busy spells.
- **Learned:**
  - Thinking tokens are hidden but billed as output tokens, and they slow the call. HIGH made replies about 9x longer in tokens for no gain on extraction.
  - ADK does not check tool args at all. The SDK's automatic function calling checks types only. Neither enforces business rules, so validate inside the tool.
  - "Valid" (matches the schema) is not "correct" (right values). Check the values by eye.
  - Two retries: validation retry in `extract()`, network backoff in `with_backoff`.
- **Model comparison** (same 10 notes, prices per 1M tokens: flash-lite $0.30 in / $2.50 out, flash $1.50 in / $9.00 out):

  | Setup | First-try valid | Avg tokens in | Avg tokens out (+thinking) | Avg seconds | Cost per call | Cost for 10 notes |
  |---|---|---|---|---|---|---|
  | flash-lite / MINIMAL | 10/10 | 105 | 115 | 1.30 | $0.000318 | $0.0032 |
  | flash-lite / HIGH | 9/10 | 108 | 941 | 3.03 | $0.002385 | $0.0239 |
  | flash / MINIMAL | 6/10 | 106 | 92 | 2.10 | $0.000985 | $0.0099 |
  | flash / HIGH | 1/10 | 125 | 915 | 6.77 | $0.008422 | $0.0842 |

  Flash rows are NOT a quality result. The free-tier key allows only 20 flash requests per day
  (error: `generate_content_free_tier_requests`, limit 20). The comparison made about 40 flash calls,
  so most calls failed with 429 and counted as misses. The script now records why each call missed.
  A clean flash run needs a fresh daily quota (20 calls = one flash setup per day) or a billed key.
  The error named `gemini-3.6-flash` while we asked for `gemini-3.5-flash`, although the API lists them as separate models.
  A teammate checked `response.model_version`: 3 of 3 calls to `gemini-3.5-flash` were answered by `gemini-3.6-flash`,
  and 3 of 3 calls to `gemini-3.5-flash-lite` were answered by `gemini-3.5-flash-lite`. So Google appears to route the
  3.5-flash name to 3.6 (teammate's result, I have not reproduced it). Atlas now logs `model_version` on every call.
- **Choice:** `gemini-3.5-flash-lite` with MINIMAL thinking. Extraction is a simple copy-the-facts task, so thinking is wasted cost. It meets the 9/10 check and is the cheapest and fastest. Open: the API also lists `gemini-3.7-flash` and `gemini-3.8-flash`, so revisit the pinned model version.
- **Cost per call type** (flash-lite, MINIMAL; per 1M tokens $0.30 in, $2.50 out):
  - Extract: measured, about 105 in and 115 out, so about $0.0003 per call (about $0.32 per 1,000 notes).
  - Weather question: estimate, not measured. Two model calls (ask, then answer with the tool result), about 500 in and 90 out in total, so about $0.0004.
  - Prices are from the pricing page as of 2026-12-01 and change often.
- **AI assistant:** I wrongly guessed that the SDK's automatic function calling behaves like ADK. Testing showed it checks types and ADK does not. Claims should be tested before they are written down.
