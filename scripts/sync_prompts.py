"""Push the local prompt registry to the LangSmith Prompt Hub.

Run this whenever you change a prompt in ``core/prompts.py`` so the hub holds
the same versioned copy (with a UI, diffs, and shareable links). Each push
creates a new commit in the hub; the local definitions remain the source of
truth that the app reads by default.

Usage:
    LANGSMITH_API_KEY=lsv2_... python -m scripts.sync_prompts

Requires a (free-tier) LangSmith account. The app itself never needs this --
it's a one-way "publish" step for collaboration and version history.
"""
from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate

from core.prompts import REGISTRY


def main() -> int:
    load_dotenv()
    if not os.getenv("LANGSMITH_API_KEY"):
        print("LANGSMITH_API_KEY is not set -- get one (free) at "
              "https://smith.langchain.com and export it first.", file=sys.stderr)
        return 1

    # Imported lazily so the rest of the project never hard-depends on the client.
    from langsmith import Client

    client = Client()
    for name, prompt in REGISTRY.items():
        # Store as a single-message chat template; {placeholders} are preserved
        # as f-string-style template variables in the hub.
        template = ChatPromptTemplate.from_template(prompt.template)
        url = client.push_prompt(name, object=template)
        print(f"pushed {name} ({prompt.version}) -> {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
