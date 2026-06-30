"""Pytest setup shared by all tests.

`core.agent` constructs a ChatOpenAI client at import time, which reads
OPENAI_API_KEY from the environment. We set a dummy key *before* any test
module imports the package so the suite runs offline with no real secret.
The client is never actually called -- tests monkeypatch it (see test_agent.py).
"""
import os

os.environ.setdefault("OPENAI_API_KEY", "test-key-not-real")
