"""Reusable multi-agent research core. No I/O framework knowledge here.

Exposes exactly one public entry point: ``run_research(topic) -> dict``.
Every channel (CLI, HTTP server, Langflow component) imports that function;
nothing in this module knows or cares how it is invoked.
"""
from typing import TypedDict
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain.agents import create_agent
from ddgs import DDGS
from langgraph.graph import StateGraph, START, END

from core import prompts

# Loads OPENAI_API_KEY (and anything else) from a local .env if present.
# Centralized here so every wrapper inherits key-loading for free.
load_dotenv()


# --- Shared state passed between agents ---
# LangGraph merges each node's returned dict into this state, so a node only
# needs to return the key(s) it changed -- not the whole state.
class ResearchState(TypedDict):
    topic: str
    raw_notes: str
    analysis: str
    brief: str


# --- Model (instantiated ONCE at import, reused across calls) ---
_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)


# --- Web search via ddgs (the maintained successor to duckduckgo-search) ---
def search_web(query: str, max_results: int = 5) -> str:
    """Return a plain-text digest of DuckDuckGo results for ``query``.

    Calls ``ddgs`` directly rather than wrapping it in a LangChain tool, so the
    project carries no dependency on the sunset ``langchain-community`` package.
    A fresh ``DDGS`` session per call avoids stale connections in the long-lived
    HTTP server.
    """
    with DDGS() as ddgs:
        results = ddgs.text(query, max_results=max_results)
    if not results:
        return "(no search results)"
    return "\n".join(f"- {r['title']}: {r['body']}" for r in results)


@tool
def web_search(query: str) -> str:
    """Search the web for current, factual information about a query.

    Use this whenever you need up-to-date facts you are not certain about.
    """
    # Best-effort: swallow search errors so a rate limit never crashes the agent
    # mid-run. The model still gets a usable (if empty) result and can proceed.
    try:
        return search_web(query)
    except Exception as e:  # noqa: BLE001 - intentionally broad; search is best-effort
        return f"(search unavailable: {e})"


# --- Agent 1: Researcher (a tool-calling ReAct agent) ---
# Unlike a hard-coded search step, the LLM itself decides whether to call
# web_search, with what query, and how many times -- genuine agentic tool use.
# Prompt is resolved from the versioned registry (local, or LangSmith Hub).
_researcher_agent = create_agent(
    _llm, [web_search], system_prompt=prompts.get_prompt_text(prompts.RESEARCHER_SYSTEM)
)


def researcher(state: ResearchState) -> dict:
    # The agent runs its own reason/act/observe loop; its final message holds
    # the summarized notes we hand to the Analyst.
    result = _researcher_agent.invoke(
        {"messages": [("user", f"Research this topic: {state['topic']}")]}
    )
    return {"raw_notes": result["messages"][-1].content}


# --- Agent 2: Analyst ---
def analyst(state: ResearchState) -> dict:
    prompt = prompts.render(prompts.ANALYST, notes=state["raw_notes"])
    return {"analysis": _llm.invoke(prompt).content}


# --- Agent 3: Writer ---
def writer(state: ResearchState) -> dict:
    prompt = prompts.render(prompts.WRITER, analysis=state["analysis"])
    return {"brief": _llm.invoke(prompt).content}


# --- Wire the graph once ---
def _build_graph():
    g = StateGraph(ResearchState)
    g.add_node("researcher", researcher)
    g.add_node("analyst", analyst)
    g.add_node("writer", writer)
    g.add_edge(START, "researcher")
    g.add_edge("researcher", "analyst")
    g.add_edge("analyst", "writer")
    g.add_edge("writer", END)
    return g.compile()


_graph = _build_graph()


# --- THE public entry point everything else calls ---
def run_research(topic: str) -> dict:
    """Run the 3-agent pipeline. Returns a JSON-serializable dict."""
    if not topic or not topic.strip():
        raise ValueError("topic must be a non-empty string")
    # Only `topic` needs seeding; LangGraph fills the rest as nodes run.
    final = _graph.invoke({"topic": topic.strip()})
    return {
        "topic": final["topic"],
        "raw_notes": final["raw_notes"],
        "analysis": final["analysis"],
        "brief": final["brief"],
    }
