"""Tests for the research core.

These never hit the network. The node functions look up their dependencies
(`_llm`, `_researcher_agent`, `search_web`, `DDGS`) as module globals at call
time, so monkeypatching those attributes on `core.agent` redirects every LLM,
agent, and search call to a fake.
"""
import pytest

import core.agent as agent


class _FakeMessage:
    """Stands in for a LangChain message; only `.content` is used by the core."""

    def __init__(self, content: str):
        self.content = content


class _EchoLLM:
    """Fake LLM that echoes the prompt it received, so tests can assert that
    one node's output flows into the next node's prompt."""

    def invoke(self, prompt: str) -> _FakeMessage:
        return _FakeMessage(prompt)


class _FakeResearcherAgent:
    """Stands in for the ReAct agent: returns canned notes with no LLM/network.
    Mirrors the real agent's return shape ({"messages": [...]})."""

    def __init__(self, notes: str = "RESEARCH_NOTES"):
        self.notes = notes

    def invoke(self, _payload) -> dict:
        return {"messages": [_FakeMessage(self.notes)]}


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Replace the researcher agent (so no tool-calling LLM runs) and the LLM
    used by the Analyst/Writer nodes."""
    monkeypatch.setattr(agent, "_llm", _EchoLLM())
    monkeypatch.setattr(agent, "_researcher_agent", _FakeResearcherAgent())


@pytest.mark.parametrize("bad", ["", "   ", "\n\t"])
def test_empty_topic_raises(bad):
    """Validation happens before the graph runs, so no LLM/agent is needed."""
    with pytest.raises(ValueError):
        agent.run_research(bad)


def test_run_research_returns_all_keys(fake_pipeline):
    result = agent.run_research("solar microgrids")

    assert set(result) == {"topic", "raw_notes", "analysis", "brief"}
    assert result["topic"] == "solar microgrids"
    # Every stage produced non-empty output.
    assert all(result[k] for k in result)
    # The researcher's notes flow into the analyst's prompt (echoed by the LLM).
    assert "RESEARCH_NOTES" in result["raw_notes"]
    assert "RESEARCH_NOTES" in result["analysis"]


def test_topic_is_stripped(fake_pipeline):
    result = agent.run_research("  quantum computing  ")
    assert result["topic"] == "quantum computing"


def test_web_search_tool_handles_failure(monkeypatch):
    """The search tool must swallow errors so a rate limit never crashes the
    agent's reason/act loop; the model gets a usable string instead."""

    def boom(query, **kw):
        raise RuntimeError("rate limited")

    monkeypatch.setattr(agent, "search_web", boom)

    out = agent.web_search.invoke({"query": "anything"})

    assert "search unavailable" in out
    assert "rate limited" in out


def test_search_web_formats_results(monkeypatch):
    """search_web turns ddgs result dicts into a plain-text digest."""

    class _FakeDDGS:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def text(self, query, max_results=5):
            return [
                {"title": "T1", "href": "h1", "body": "B1"},
                {"title": "T2", "href": "h2", "body": "B2"},
            ]

    monkeypatch.setattr(agent, "DDGS", _FakeDDGS)

    out = agent.search_web("anything")

    assert "T1" in out and "B1" in out
    assert "T2" in out and "B2" in out


def test_search_web_handles_no_results(monkeypatch):
    class _EmptyDDGS:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def text(self, query, max_results=5):
            return []

    monkeypatch.setattr(agent, "DDGS", _EmptyDDGS)

    assert agent.search_web("anything") == "(no search results)"
