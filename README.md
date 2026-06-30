# Agentic Research Assistant

[![CI](https://github.com/AleksanderDudek/agentic-research-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/AleksanderDudek/agentic-research-assistant/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A small multi-agent **Research Assistant** built **once** as a plain Python
function and run **four ways**: standalone CLI, Langflow, Make, and a hosted API.

![demo](assets/demo.gif)

## What this demonstrates

- **Multi-agent orchestration with LangGraph** — a typed `StateGraph` wires three
  cooperating nodes (Researcher → Analyst → Writer) into a pipeline.
- **Agentic tool use** — the Researcher is a tool-calling agent (LangChain's
  `create_agent`): the LLM itself decides whether to call the `web_search` tool,
  with what query, and how many times — not a hard-coded search step.
- **Separation of concerns** — all logic lives in one framework-agnostic core
  (`run_research(topic) -> dict`); CLI, HTTP, and Langflow are thin wrappers that
  import it. Adding a new channel never touches the agent logic.
- **Production-minded details** — constant-time API-token auth, best-effort search
  with graceful degradation, input validation, and an infra-as-code deploy
  (`render.yaml` + `Dockerfile`).
- **Observability-ready** — opt-in [LangSmith](https://smith.langchain.com)
  tracing via env vars; every node, tool call, and token is traced with zero
  code changes (off by default — no account needed to run).
- **Versioned prompts** — prompts are first-class artifacts in `core/prompts.py`
  (versioned in git), syncable to the LangSmith Prompt Hub via
  `scripts/sync_prompts.py` for UI-based versioning and collaboration.
- **Evaluation suite** — a golden dataset scored by deterministic structural
  checks (exactly 5 bullets, no empty stages) and LLM-as-judge metrics
  (relevance, faithfulness/anti-hallucination), runnable locally or through
  LangSmith. See [Prompts & evaluation](#prompts--evaluation).
- **Tested & CI-backed** — `pytest` suite runs offline (mocked LLM/search/agent)
  on Python 3.10–3.12 via GitHub Actions.

Three tiny cooperating agents run in sequence via LangGraph:

```
topic --> [Researcher] --raw notes--> [Analyst] --key points--> [Writer] --> brief
```

The golden rule: **`core/agent.py` knows nothing about CLI, HTTP, Langflow, or
Make.** It exposes one function, `run_research(topic: str) -> dict`. Every other
file is a thin wrapper that imports it.

> **On tool use:** the Researcher node is a tool-calling agent built with
> LangChain's `create_agent` — the LLM runs a reason/act/observe loop and
> decides when to invoke `web_search`. The Analyst and Writer are deliberately
> kept as deterministic single-shot nodes; not every step needs to be an agent.

## Requirements

- Python **3.10+** (uses `str | None` syntax).
- An OpenAI API key (`OPENAI_API_KEY`).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # then put your real OPENAI_API_KEY in .env
```

### Way 1 - CLI

```bash
python run_cli.py "impact of remote work on team productivity"
```

### Ways 2/3/4 - HTTP API

```bash
uvicorn server:app --host 0.0.0.0 --port 8000 --reload

curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer change-me" \
  -d '{"topic": "benefits of solar microgrids"}'
```

## Project layout

| File | Role | Imports core? |
|---|---|---|
| `core/agent.py` | The agent logic (the brain) | it *is* the core |
| `core/prompts.py` | Versioned prompt registry | — |
| `run_cli.py` | Local CLI | yes |
| `server.py` | FastAPI HTTP API (local + hosted) | yes |
| `langflow_component.py` | Native Langflow component | yes |
| `evals/` | Golden dataset + evaluators + runner | yes |
| `scripts/sync_prompts.py` | Push prompts to LangSmith Prompt Hub | — |
| `render.yaml` | Render deploy config (infra-as-code) | — |
| `Dockerfile` | Optional container build | — |

## Prompts & evaluation

**Prompts** live in [`core/prompts.py`](core/prompts.py) as versioned `Prompt`
objects — the single source of truth, versioned in git and reviewed in PRs.
Publish them to the LangSmith Prompt Hub (UI, diffs, shareable links) with:

```bash
make sync-prompts          # = python -m scripts.sync_prompts  (needs LANGSMITH_API_KEY)
```

Set `USE_LANGSMITH_PROMPTS=true` to pull the latest hub version at runtime;
it falls back to local on any error, so the app always runs offline.

**Evaluation** runs a golden dataset ([`evals/dataset.jsonl`](evals/dataset.jsonl))
through the pipeline and scores each result on two tiers — deterministic
**structural** checks (exactly 5 bullets, no empty stages, JSON-serializable)
and **LLM-as-judge** metrics (relevance, faithfulness/anti-hallucination):

```bash
make eval                  # full suite, local backend (needs OPENAI_API_KEY)
make eval-structural       # deterministic checks only — free, no LLM calls
make eval-langsmith        # run through LangSmith, traced in the UI
```

The structural evaluators are also unit-tested in CI, so the output contract is
guarded on every push without spending tokens.

## Deploying (Render, free tier)

Push to GitHub (`.env` is gitignored), then create a **Blueprint** service on
Render pointing at this repo. It reads `render.yaml`. Set `OPENAI_API_KEY` and
`AGENT_API_TOKEN` as dashboard secrets. The free tier sleeps after ~15 min idle
(30-60s cold start).

> Deploying to **Heroku/Railway** instead? Those read a `Procfile` (Render does
> not). Add one:
> ```
> web: uvicorn server:app --host 0.0.0.0 --port $PORT
> ```

## Notes

- **Search:** the `web_search` tool wraps `ddgs` (the maintained successor to the
  frozen `duckduckgo-search`). No API key needed, but it rate-limits; swap in
  Tavily or SerpAPI for anything beyond a demo. The tool catches search errors so
  a rate limit never crashes the agent mid-run.
- **Observability (LangSmith):** fully opt-in. Set `LANGSMITH_TRACING=true` and
  `LANGSMITH_API_KEY` (see `.env.example`) and every run is traced automatically
  — no code changes. Leave them unset and tracing stays off, so the project runs
  with nothing but an `OPENAI_API_KEY`.
- **Switching to Claude:** replace `langchain-openai` with `langchain-anthropic`,
  set `ANTHROPIC_API_KEY`, and swap `ChatOpenAI` for `ChatAnthropic` in
  `core/agent.py`. Nothing else changes.
