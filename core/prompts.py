"""Centralized, versioned prompts -- the project's single source of truth.

Prompts are treated as first-class, versioned artifacts here rather than string
literals scattered through the agent code. Each carries a semantic ``version``
so a wording change is visible in code review and git history.

They can also be synced to the **LangSmith Prompt Hub** for UI-based versioning
and collaboration (run ``python scripts/sync_prompts.py``). The agent reads
these local definitions by default, so the project always runs offline. Set
``USE_LANGSMITH_PROMPTS=true`` (with a ``LANGSMITH_API_KEY``) to pull the latest
hub version at runtime instead, falling back to local on any error.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Prompt:
    """A named, versioned prompt template.

    ``name`` doubles as the LangSmith Prompt Hub repo name. ``version`` is a
    human-facing tag (bump it on any wording change) -- the authoritative
    history lives in git, and in the hub once synced.
    """

    name: str
    version: str
    template: str  # may contain {placeholders} filled via render()

    def format(self, **kwargs: str) -> str:
        return self.template.format(**kwargs)


RESEARCHER_SYSTEM = Prompt(
    name="research-assistant-researcher",
    version="v1",
    template=(
        "You are a research assistant. Use the web_search tool to gather "
        "current, factual information about the user's topic, then summarize "
        "the most relevant factual points in 6-8 short lines. Prefer concrete "
        "facts."
    ),
)

ANALYST = Prompt(
    name="research-assistant-analyst",
    # v2: emit 5 source points (was 4) so the Writer's "exactly 5 bullets"
    # contract maps 1:1 to real material instead of forcing an invented point.
    version="v2",
    template=(
        "You are an analyst. From these notes, extract the 4 most important "
        "insights and 1 risk or open question (5 points total).\n\n"
        "Notes:\n{notes}"
    ),
)

WRITER = Prompt(
    name="research-assistant-writer",
    # v2: added grounding rules to fix faithfulness misses where the writer
    # introduced meta-commentary / claims not present in the analysis.
    version="v2",
    template=(
        "You are a writer. Turn the analysis below into a clean brief of "
        "exactly 5 bullet points, each one sentence, in plain language.\n\n"
        "Rules:\n"
        "- Use ONLY facts and claims stated in the analysis. Do not add new "
        "facts, statistics, examples, or recommendations of your own.\n"
        "- No meta-commentary (e.g. \"it is important to understand...\"). "
        "Every bullet must restate something from the analysis.\n"
        "- If the analysis lacks enough material for 5 distinct points, "
        "rephrase or split existing points rather than inventing new ones.\n\n"
        "Analysis:\n{analysis}"
    ),
)

# Every prompt, keyed by hub name -- used by scripts/sync_prompts.py.
REGISTRY: dict[str, Prompt] = {
    p.name: p for p in (RESEARCHER_SYSTEM, ANALYST, WRITER)
}


def _extract_template(pulled: object) -> str | None:
    """Recover the raw template string from a pulled LangSmith prompt object,
    tolerating both ChatPromptTemplate and PromptTemplate shapes."""
    messages = getattr(pulled, "messages", None)
    if messages:
        inner = getattr(messages[0], "prompt", None)
        tmpl = getattr(inner, "template", None)
        if isinstance(tmpl, str):
            return tmpl
    tmpl = getattr(pulled, "template", None)
    return tmpl if isinstance(tmpl, str) else None


def get_prompt_text(prompt: Prompt) -> str:
    """Return the prompt's template text.

    Local-first: returns ``prompt.template`` unless ``USE_LANGSMITH_PROMPTS`` is
    enabled, in which case it pulls the latest hub version and falls back to
    local on any error (offline, missing key, network failure, shape change).
    """
    if os.getenv("USE_LANGSMITH_PROMPTS", "").lower() != "true":
        return prompt.template
    try:
        from langsmith import Client

        pulled = Client().pull_prompt(prompt.name)
        return _extract_template(pulled) or prompt.template
    except Exception:  # noqa: BLE001 - hub is optional; never break the agent
        return prompt.template


def render(prompt: Prompt, **kwargs: str) -> str:
    """Resolve a prompt (local or hub) and fill its placeholders."""
    return get_prompt_text(prompt).format(**kwargs)
