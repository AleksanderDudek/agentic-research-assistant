"""Ways 2, 3 & 4 - HTTP wrapper so Langflow, Make, or anything else can
call the agent. Local dev:

    uvicorn server:app --host 0.0.0.0 --port 8000 --reload
"""
import os
import secrets

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from core.agent import run_research

load_dotenv()
API_TOKEN = os.getenv("AGENT_API_TOKEN")

app = FastAPI(title="Research Assistant Agent")

# Needed only if a *browser* (web frontend) calls this API directly.
# Server-to-server callers (Make, Langflow, curl) don't need CORS.
# Tighten allow_origins to your real frontend domain in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class Req(BaseModel):
    topic: str


def _check(auth: str | None):
    """Constant-time bearer-token guard. Skipped if no token is configured."""
    if API_TOKEN:
        expected = f"Bearer {API_TOKEN}"
        if not auth or not secrets.compare_digest(auth, expected):
            raise HTTPException(status_code=401, detail="unauthorized")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research")
def research(req: Req, authorization: str | None = Header(default=None)):
    _check(authorization)
    try:
        return run_research(req.topic)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
