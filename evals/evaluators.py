"""Evaluators for the research pipeline.

Every evaluator has the signature ``(inputs: dict, outputs: dict) -> dict`` and
returns ``{"key": str, "score": bool | float, "comment"?: str}`` -- the shape
LangSmith's ``evaluate()`` expects, and simple enough for the local runner to
consume directly. ``outputs`` is whatever ``run_research`` returns
(``topic``, ``raw_notes``, ``analysis``, ``brief``).

Two tiers:
  * **structural** -- deterministic, free, run in CI. Check the output contract.
  * **judge**      -- LLM-as-judge, cost tokens. Check relevance & faithfulness.
"""
from __future__ import annotations

import json

from pydantic import BaseModel, Field

# ----------------------------- structural tier -----------------------------

_BULLET_PREFIXES = ("-", "*", "•")


def _count_bullets(text: str) -> int:
    return sum(1 for ln in text.splitlines() if ln.strip().startswith(_BULLET_PREFIXES))


def brief_has_five_bullets(inputs: dict, outputs: dict) -> dict:
    """The Writer's contract is 'exactly 5 bullet points'."""
    n = _count_bullets(outputs.get("brief", ""))
    return {"key": "brief_has_5_bullets", "score": n == 5, "comment": f"{n} bullets"}


def all_stages_nonempty(inputs: dict, outputs: dict) -> dict:
    """Every pipeline stage must produce non-empty output."""
    keys = ("raw_notes", "analysis", "brief")
    missing = [k for k in keys if not str(outputs.get(k, "")).strip()]
    return {
        "key": "all_stages_nonempty",
        "score": not missing,
        "comment": f"missing: {missing}" if missing else "ok",
    }


def output_is_json_serializable(inputs: dict, outputs: dict) -> dict:
    """The public contract promises a JSON-serializable dict."""
    try:
        json.dumps(outputs)
        ok = True
    except (TypeError, ValueError):
        ok = False
    return {"key": "json_serializable", "score": ok}


STRUCTURAL_EVALUATORS = [
    brief_has_five_bullets,
    all_stages_nonempty,
    output_is_json_serializable,
]

# ------------------------------- judge tier --------------------------------


class _Judgment(BaseModel):
    passed: bool = Field(description="True if the criterion is satisfied.")
    reasoning: str = Field(description="One sentence justifying the verdict.")


_judge = None  # lazily constructed so importing this module needs no API call


def _get_judge():
    """Build the judge LLM once, on first use. Temperature 0 for stable grading."""
    global _judge
    if _judge is None:
        from langchain_openai import ChatOpenAI

        _judge = ChatOpenAI(model="gpt-4o-mini", temperature=0).with_structured_output(
            _Judgment
        )
    return _judge


def brief_on_topic(inputs: dict, outputs: dict) -> dict:
    """Judge: is the brief actually about the requested topic?"""
    verdict = _get_judge().invoke(
        "You are a strict evaluator. Decide whether the BRIEF is on-topic and "
        "relevant to the TOPIC. Answer passed=true only if it clearly is.\n\n"
        f"TOPIC: {inputs.get('topic', '')}\n\nBRIEF:\n{outputs.get('brief', '')}"
    )
    return {"key": "relevance", "score": verdict.passed, "comment": verdict.reasoning}


def brief_faithful_to_notes(inputs: dict, outputs: dict) -> dict:
    """Judge: is every claim in the brief grounded in the notes/analysis?

    This is the anti-hallucination check -- the most important quality metric
    for a retrieval-then-summarize pipeline."""
    verdict = _get_judge().invoke(
        "You are a strict evaluator checking for hallucination. Decide whether "
        "every factual claim in the BRIEF is supported by the NOTES or ANALYSIS. "
        "Answer passed=false if the brief introduces facts not found there.\n\n"
        f"NOTES:\n{outputs.get('raw_notes', '')}\n\n"
        f"ANALYSIS:\n{outputs.get('analysis', '')}\n\n"
        f"BRIEF:\n{outputs.get('brief', '')}"
    )
    return {"key": "faithfulness", "score": verdict.passed, "comment": verdict.reasoning}


JUDGE_EVALUATORS = [brief_on_topic, brief_faithful_to_notes]

ALL_EVALUATORS = STRUCTURAL_EVALUATORS + JUDGE_EVALUATORS
