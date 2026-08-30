# AI Formula Builder

A backend service that turns plain-English requests into structured, safely-executable
formulas for a contractor CRM (windows / roofing / siding leads). A user types something
like *"if job_value is over 8000 tag as high_value"* or *"commission is 10% of job_value
plus 50"*, the LLM proposes a structured formula, and — after a human confirms it — the
formula is saved and can be run against the job records.

This is an independent rebuild of a concept I implemented for a client CRM project under
NDA. No client code, data, or branding is used here — this is fresh code against dummy
contractor data.

## Why it's built this way

**LLM output is never `eval()`'d.** A real product can't hand an LLM's text straight to
Python's `eval` — that's an arbitrary code execution hole. Instead, the LLM (or the mock
provider) only ever returns a structured proposal (`formula_type`, `target_field`,
`expression`, `description`), and `expression` is parsed into a Python AST and walked by
a whitelist-only interpreter (`app/services/expression_evaluator.py`) that permits just:
comparisons, `+ - * / % **`, `and` / `or`, and `abs/round/min/max`. Anything else —
attribute access, imports, arbitrary calls, unknown field names — is rejected before it
ever touches a database record.

**Confirm-before-save.** `/formulas/generate` only *proposes* a formula and validates it
against the safe evaluator; nothing is persisted or run until the caller explicitly
`POST`s it to `/formulas`. This mirrors the real product's UX: the user always reviews
what the AI is about to do before it touches their data.

**Pluggable LLM provider.** `LLM_PROVIDER=mock` (default) uses a deterministic
regex-based provider so the whole thing runs and is testable with zero API cost.
`LLM_PROVIDER=openrouter` or `LLM_PROVIDER=nvidia` swap in a real call to OpenRouter's or
NVIDIA's OpenAI-compatible APIs using function calling to force the same structured output
shape. All three implement the same `LLMProvider` interface, so the rest of the app
doesn't know or care which one answered.

## Data model

`Job` — a contractor lead/deal: customer, location, `job_type` (roofing/siding/windows/
gutters), material, size (`measurement_sqft` or `window_count`), `job_value`, pipeline
`stage`, plus `tags` (list) and `computed_fields` (dict) that formulas write into.

`Formula` — a saved formula: the original prompt, `formula_type` (`rule` | `computed`),
`target_field` (tag name for rules, output field name for computed formulas),
`expression`, and a human-readable `description`.

## API

| Method | Path                        | Description                                      |
|--------|-----------------------------|---------------------------------------------------|
| POST   | `/jobs`                     | Create a job record                               |
| GET    | `/jobs`                     | List job records                                  |
| POST   | `/formulas/generate`        | NL prompt → structured `FormulaProposal` (not saved) |
| POST   | `/formulas`                 | Save a confirmed formula                          |
| GET    | `/formulas`                 | List saved formulas                               |
| POST   | `/formulas/{id}/execute`    | Run a saved formula against all jobs              |

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env      # defaults to LLM_PROVIDER=mock, no API key needed
python seed.py             # loads 8 dummy contractor jobs
uvicorn app.main:app --reload
```

Then, e.g.:

```bash
curl -X POST localhost:8000/formulas/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "if job_value is over 15000 tag as premium_lead"}'
```

If port 8000 is already taken by something else on your machine, run on a different port
(`uvicorn app.main:app --reload --port 8123`) and point the UI at it — see the `API_BASE_URL`
note below.

To use a real LLM instead of the mock, set in `.env` — either:

```
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=openai/gpt-4o-mini
```

or:

```
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=nvapi-...
NVIDIA_MODEL=openai/gpt-oss-20b
```

`gpt-oss-20b` is a reasoning model, so the NVIDIA provider passes `reasoning_effort: low`
to keep it from burning its whole token budget thinking before it emits the tool call.

## UI

A small Streamlit front end talks to the API over HTTP (it's a separate process — the API
has no knowledge of it). With the API running from the step above, in another terminal:

```bash
streamlit run ui/streamlit_app.py
```

It gives you: a jobs table + add-job form, a "describe the formula in plain English" box
that shows the AI's proposal before you confirm it, and a saved-formulas list with an
Execute button that reruns the whole formula against every job.

The UI defaults to `http://localhost:8000` for the API. If you ran the API on a different
port, point the UI at it instead:

```bash
API_BASE_URL=http://localhost:8123 streamlit run ui/streamlit_app.py
```

## Tests

```bash
pytest -q
```

Covers the safe expression evaluator (including that disallowed calls/fields/syntax are
rejected), the mock provider's prompt parsing, and the full generate → save → execute API
flow.

## Stack

Python, FastAPI, SQLAlchemy (SQLite), Pydantic, pytest, Streamlit. LLM: OpenRouter
(OpenAI-compatible function calling) with a mock provider for offline development.
