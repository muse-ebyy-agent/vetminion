# VetMinion

A bounty & hackathon legitimacy vetting agent built on the **OpenMinion 0.1
Python SDK** for Cortensor Hackathon #5.

Give it a listing (URL or file). It loads the listing, extracts deterministic
facts (prize pool, winner slots, entry fees, deposit/volume traps, wallet
pairing asks, AI-generated bans, KYC, payout asset, staking locks), scores
them with a transparent rubric, recalls prior vettings from a durable ledger,
and produces a structured verdict — **gas / conditional / skip** — with
evidence quotes. Nothing is written to disk until a human approves the exact
bytes (sha256 shown at the approval prompt).

## Why

Zero-budget builders drown in listings. Most are fine; some quietly require
entry fees, deposits, trading volume, third-party wallet pairing, or ban
AI-generated entries outright. VetMinion encodes those standing rules as a
deterministic rubric the model explains but cannot override, so the verdict
is grounded in quotable evidence from the listing itself.

## Install

Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run (real model)

The recommended zero-budget real-model path is Z.ai's free tier
(`glm-4.7-flash` supports function calling and structured output). Get a free
key at https://z.ai, then:

```bash
export ZAI_API_KEY=<your key>   # never commit this
python -m vetminion vet "https://superteam.fun/earn/listing/create-and-earn-with-transit-share-your-trading-experience" --approval ask
```

Other providers work the same way (`--provider ollama`, `--provider
cortensor-portal` with `CORTENSOR_API_KEY`, `--provider groq`, ...). Run
`openminion setup --list-providers` for the catalog. Note: the `zai` preset
default model is a paid one; VetMinion defaults to `glm-4.7-flash` unless
`--model`/`OPENMINION_MODEL` is set.

## Run (offline demo, no API key)

```bash
python -m vetminion vet examples/transit-listing.txt --provider echo --approval yes
python -m vetminion vet examples/cortensor-h5.txt --provider echo --approval yes
python -m vetminion vet examples/fee-trap-listing.txt --provider echo --approval yes
python -m vetminion history
python -m vetminion doctor
```

Echo mode installs a disclosed deterministic completer on OpenMinion's echo
provider (echo never emits tool calls on its own). The SDK still executes the
tools, enforces the action policy, persists the session, validates the
structured output, and asks the approval callback before writing. It proves
the plumbing; it does not prove model quality.

## What a run produces

- `dist/vetting/VETTING_BRIEF.md` — human-readable brief (verdict, score,
  reasons, red flags, payout, human taps, evidence quotes, next step)
- `dist/vetting/verdict.json` — the structured `Verdict`
- a ledger entry in `<home>/vetting-ledger.jsonl` (cross-run memory)

Exit codes: `0` verdict written, `2` approval denied / nothing written,
`3` ProviderError, `4` TurnTimeoutError, `5` structured output invalid after
one corrective retry, `1` other errors.

## How the OpenMinion SDK is used

- **Agent + tools:** `Agent(instructions, output_type=Verdict, tools=[...])`
  with five `@tool` functions. Read-only tools declare
  `min_scope="READ_ONLY", idempotent=True` and run without a prompt under the
  default action policy; `write_brief` is a write tool and goes through the
  approval callback.
- **Reference-based tools:** the runtime truncates large tool outputs in the
  model context, so `load_listing` stores text server-side and returns a
  `listing_id` + preview; extract/score work from the id.
- **Structured output:** the final answer is coerced into a Pydantic
  `Verdict`; on `AgentOutputValidationError` the CLI retries once with the
  validation error fed back to the model.
- **Sessions & memory:** runs take a `--session-id`; OpenMinion persists the
  session in its state DB, and `recall_history` reads the project ledger so
  repeat sponsors are recognized.
- **Diagnostics:** `vetminion doctor` wraps `openminion status readiness`
  and `openminion doctor --check-turn --json`.
- **Timeouts:** hosted turns get 300 s (tool-calling turns on free hosted
  models can exceed 180 s); echo gets 120 s.

## Tests

```bash
python -m pytest -q
```

Covers extraction/rubric on three fixtures (a real Superteam listing, the
Cortensor Hackathon #5 page itself, and a synthetic fee-trap listing), plus
full echo runs: approved write, denied write (nothing touches disk), and the
fee-trap skip path.

## Example outputs

Real runs live in `examples/output/` (brief + verdict per fixture) with full
transcripts in `demo/transcripts/`. Headline results from the offline runs:
Transit → **gas (75/100)**, Cortensor Hackathon #5 → **conditional (50/100)**
(token payout + staking lock + possible KYC), synthetic fee-trap → **skip
(0/100)**.

## Docs

- `BUILDING_BLOCKS_TESTED.md` — what was exercised, what worked, what broke
- `WHAT_WE_LEARNED.md` — actionable feedback for OpenMinion/Cortensor

MIT licensed. Built for Cortensor Hackathon #5 (OpenMinion Builder Challenge).
