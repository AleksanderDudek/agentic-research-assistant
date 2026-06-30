# Integration reference — exact field values

Copy-paste configs for wiring the running `server.py` into Langflow and Make.
Start the server first (local):

```bash
source .venv/bin/activate
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

Your endpoint: `POST http://localhost:8000/research`
Auth header: `Authorization: Bearer <AGENT_API_TOKEN from .env>`
Request body: `{"topic": "<string>"}`
Response: `{"topic", "raw_notes", "analysis", "brief"}`  (all strings)

---

## §6 — Langflow

### Option A — API Request component (easiest)

Add these components and wire `Text Input -> API Request -> Chat Output`:

| API Request field | Value |
|---|---|
| **Method** | `POST` |
| **URL** | `http://localhost:8000/research` |
| **Headers** | `{"Content-Type": "application/json", "Authorization": "Bearer <YOUR_AGENT_API_TOKEN>"}` |
| **Body** | `{"topic": "{{text_input_value}}"}` |

Notes:
- If Langflow runs in Docker (not bare-metal), `localhost` points at the *container*, not your host — use `http://host.docker.internal:8000/research` instead.
- The response is JSON; map `brief` into the Chat Output (path `result.brief` or `data.brief` depending on the Langflow version's parse).

### Option B — Native custom component

File: `langflow_component.py` (already in this project; imports the same `run_research`).

Launch Langflow so it can both **find** the file and **import** `core.agent`:

```bash
# from the project root, in an env where `core` is importable
PYTHONPATH=. LANGFLOW_COMPONENTS_PATH=. langflow run
```

Then the **Research Assistant** block appears in the component sidebar. Drag it
in, give it a Topic input, connect a Chat Output.

> Langflow's heavy dependency tree can conflict with this project's pins. If so,
> install Langflow in a **separate** venv (this repo uses `.venv-langflow/`) and
> either use Option A, or ensure that separate env also has this project on
> `PYTHONPATH` so `core.agent` imports.

---

## §7 — Make

Make's cloud servers **cannot reach `localhost`**. Expose the server first:

```bash
ngrok config add-authtoken <YOUR_TOKEN>   # one-time
ngrok http 8000                            # -> https://<random>.ngrok-free.app
```

...or deploy to Render for a permanent URL (see README / guide §8).

### HTTP > Make a request module

| Field | Value |
|---|---|
| **URL** | `https://<your-ngrok-or-render-url>/research` |
| **Method** | `POST` |
| **Headers** | `Content-Type: application/json` and `Authorization: Bearer <YOUR_AGENT_API_TOKEN>` |
| **Body type** | Raw |
| **Content type** | JSON (application/json) |
| **Request content** | `{ "topic": "{{1.topic}}" }`  (`{{1.topic}}` = field from the trigger module) |
| **Parse response** | **Yes** (so `{{2.brief}}` etc. are available downstream) |
| **Timeout** | Raise to max — 3 LLM calls (+ possible cold start) can exceed Make's ~40s default |

> **ngrok free only:** add a third header `ngrok-skip-browser-warning: true` to
> bypass ngrok's interstitial warning page. Server-to-server calls usually skip
> it anyway, but this header guarantees it. Not needed on Render.

Downstream, reference `{{2.brief}}`, `{{2.analysis}}`, `{{2.raw_notes}}`,
`{{2.topic}}` (module number `2` = the HTTP module).

### Simulate a Make call locally (sanity check before building the scenario)

```bash
TOK=$(grep '^AGENT_API_TOKEN=' .env | sed 's/^AGENT_API_TOKEN=//' | xargs)
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOK" \
  -d '{"topic": "tidal energy viability"}'
```

A `200` with the four-key JSON means Make will succeed too, once it can reach the URL.
