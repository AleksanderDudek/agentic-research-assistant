"""Offline tests for the structural evaluators and prompt registry.

The structural evaluators are deterministic (no LLM), so they run in CI for
free. The LLM-judge evaluators are exercised separately via `evals.run_eval`
and are not unit-tested here (they need a live model).
"""
from evals.evaluators import (
    all_stages_nonempty,
    brief_has_five_bullets,
    output_is_json_serializable,
)

_GOOD = {
    "topic": "t",
    "raw_notes": "notes",
    "analysis": "analysis",
    "brief": "- a\n- b\n- c\n- d\n- e",
}


def test_brief_has_five_bullets_passes_on_exactly_five():
    assert brief_has_five_bullets({}, _GOOD)["score"] is True


def test_brief_has_five_bullets_fails_on_four():
    four = {**_GOOD, "brief": "- a\n- b\n- c\n- d"}
    res = brief_has_five_bullets({}, four)
    assert res["score"] is False
    assert "4" in res["comment"]


def test_all_stages_nonempty_detects_blank_stage():
    blank = {**_GOOD, "analysis": "   "}
    res = all_stages_nonempty({}, blank)
    assert res["score"] is False
    assert "analysis" in res["comment"]


def test_all_stages_nonempty_passes_when_full():
    assert all_stages_nonempty({}, _GOOD)["score"] is True


def test_output_is_json_serializable():
    assert output_is_json_serializable({}, _GOOD)["score"] is True
    bad = {**_GOOD, "brief": {1, 2, 3}}  # a set is not JSON-serializable
    assert output_is_json_serializable({}, bad)["score"] is False


def test_prompt_registry_is_complete_and_versioned():
    from core import prompts

    assert set(prompts.REGISTRY) == {
        "research-assistant-researcher",
        "research-assistant-analyst",
        "research-assistant-writer",
    }
    for prompt in prompts.REGISTRY.values():
        assert prompt.version
        assert prompt.template.strip()


def test_render_fills_placeholders():
    from core import prompts

    out = prompts.render(prompts.ANALYST, notes="HELLO_NOTES")
    assert "HELLO_NOTES" in out
