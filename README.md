# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first CRM module for pharma field representatives to log interactions with Healthcare
Professionals (HCPs) via a **structured form** or a **conversational chat interface**, powered by
a **LangGraph** agent backed by **Groq** LLMs.

Built for: Naukri Round 1 Technical Assignment — AI-First CRM HCP Module.

## Tech Stack

| Layer | Choice |
|---|---|
| Frontend | React + Redux Toolkit, Google Inter font |
| Backend | Python, FastAPI |
| AI Agent Framework | LangGraph |
| LLM | Groq — `gemma2-9b-it` (primary), `llama-3.3-70b-versatile` (fallback) |
| Database | PostgreSQL (SQLAlchemy ORM) |

## Architecture

```
┌─────────────────────┐        REST/JSON        ┌──────────────────────┐
│  React + Redux SPA   │ ───────────────────────▶ │   FastAPI backend    │
│  - Structured form    │                          │   /api/hcps           │
│  - Chat panel          │ ◀─────────────────────── │   /api/interactions   │
└─────────────────────┘                           │   /api/chat            │
                                                    └──────────┬────────────┘
                                                               │
                                                     LangGraph StateGraph
                                                     START → agent → tools → agent → END
                                                               │
                                            ┌──────────────────┴──────────────────┐
                                            │  Groq LLM (gemma2-9b-it / llama-3.3) │
                                            └──────────────────┬──────────────────┘
                                                               │
                                            5 tools: log_interaction, edit_interaction,
                                            search_hcp_history, suggest_followup,
                                            analyze_sentiment
                                                               │
                                                        PostgreSQL (hcps, interactions)
```

### Role of the LangGraph agent

The agent is the reasoning layer sitting between the chat UI and the database. When a rep types a
free-text message (e.g. *"Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared
brochure"*), the agent decides — via Groq function-calling — which tool(s) to invoke, executes
them against Postgres, and returns a natural-language confirmation. It removes the need for the
rep to fill every form field manually: the LLM extracts entities (HCP name, topics, materials,
sentiment, outcomes) and the agent persists them. The same agent can also answer "what did I
discuss with Dr. Sharma last time?" (`search_hcp_history`) or "what should I do next?"
(`suggest_followup`) without leaving the chat.

### The 5 LangGraph tools (`backend/app/agent/tools.py`)

1. **`log_interaction`** *(mandatory)* — Takes a free-text note, calls the LLM with an extraction
   prompt to pull out `hcp_name`, `interaction_type`, `topics_discussed`, `materials_shared`,
   `samples_distributed`, `sentiment`, `outcomes`, `follow_up_actions` as JSON, then creates the
   HCP (if new) and the `Interaction` row in Postgres.
2. **`edit_interaction`** *(mandatory)* — Takes an `interaction_id` and natural-language
   instructions (e.g. *"change sentiment to positive, add that we left a sample"*), asks the LLM
   to produce a JSON patch against the current record, and applies it via `PATCH
   /api/interactions/{id}`.
3. **`search_hcp_history`** — Looks up an HCP by (partial) name and returns their last 5 logged
   interactions, so the agent/rep has context before logging a new one.
4. **`suggest_followup`** — Given an interaction summary, asks the LLM for 2–3 concrete next-best
   actions (e.g. "schedule follow-up in 2 weeks", "send Phase III PDF").
5. **`analyze_sentiment`** — Classifies HCP sentiment (positive/neutral/negative) from free text,
   used both standalone and inside `log_interaction`.

The graph itself (`backend/app/agent/graph.py`) is a `StateGraph` with two nodes: `agent` (calls
the Groq model bound to the 5 tools) and `tools` (a `ToolNode` that executes whichever tool the
model requested). `tools_condition` routes back and forth until the model responds with plain text,
at which point the graph reaches `END`.

**Mock mode:** if `GROQ_API_KEY` is not set in `backend/.env`, the backend automatically falls back
to a small keyword router (`_run_mock` in `graph.py`) so the whole app — form, chat, DB — still
works end-to-end for a demo without a live key.

**Model fallback note:** `gemma2-9b-it` (the model mandated by the assignment spec) has since been
deprecated on Groq's platform. The agent still requests it first for spec compliance, but
`backend/app/agent/graph.py`'s `agent_node` catches any failure from the primary model and
transparently retries with `groq_fallback_model` (`llama-3.3-70b-versatile`), so a single
retired/renamed model on Groq's side doesn't take the whole agent down. If Groq retires the
fallback too, just update `GROQ_FALLBACK_MODEL` in `.env` to whatever Groq currently recommends
(see `console.groq.com/docs/models`).

## Project Structure

```
backend/
  app/
    agent/
      graph.py       # LangGraph StateGraph (agent + tools nodes)
      tools.py        # the 5 tools
      llm.py           # Groq client + mock fallback
      state.py
    routers/
      hcps.py, interactions.py, chat.py
    models.py          # SQLAlchemy: HCP, Interaction
    schemas.py          # Pydantic schemas
    crud.py               # DB access helpers
    main.py                # FastAPI app
  seed.py                    # optional demo data
  requirements.txt
  .env.example
frontend/
  src/
    components/
      LogInteractionForm.jsx   # structured form (left panel)
      ChatAssistant.jsx           # AI chat panel (right panel)
    store/                          # Redux Toolkit slices
    api/client.js                    # axios API client
  package.json
docker-compose.yml    # Postgres
```

## Setup & Run

### 1. Database (Postgres via Docker)

```bash
docker compose up -d
```

This starts Postgres on `localhost:5432` with db `crm_hcp`, user `crm_user`, password
`crm_password` (see `docker-compose.yml`). No local Postgres install? Change `DATABASE_URL` in
`backend/.env` to point at any Postgres instance you have instead.

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: paste your GROQ_API_KEY (get one free at https://console.groq.com/keys)
# Leave GROQ_API_KEY blank to run in mock mode.
uvicorn app.main:app --reload --port 8000
```

Tables are auto-created on first run. Optionally seed demo HCPs:

```bash
python seed.py
```

Backend runs at `http://localhost:8000` (docs at `/docs`).

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env    # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Frontend runs at `http://localhost:5173`.

### 4. Try it

- **Structured form**: fill in HCP name, topics, sentiment, etc. and click "Save Interaction".
- **Chat panel**: type something like `Met Dr. Smith, discussed Product X efficacy, positive
  sentiment, shared brochure` and hit "Log" — the agent extracts fields and creates the record.
  Ask `What did I discuss with Dr. Smith last time?` to trigger `search_hcp_history`, or `What
  should I follow up on?` to trigger `suggest_followup`.

## API Reference

| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/api/hcps` | list / create HCPs |
| GET/POST | `/api/interactions` | list / create interactions (structured form) |
| PATCH | `/api/interactions/{id}` | edit an interaction |
| POST | `/api/chat` | send a message to the LangGraph agent |
| GET | `/api/health` | health check + whether running in mock mode |

## Deliverables Checklist (per assignment)

- [x] React + Redux frontend with structured form + chat interface
- [x] FastAPI backend
- [x] LangGraph agent with 5 tools (2 mandatory: log/edit + 3 extra)
- [x] Groq `gemma2-9b-it` primary / `llama-3.3-70b-versatile` fallback
- [x] PostgreSQL via SQLAlchemy
- [x] Google Inter font
- [ ] Record a 10–15 min walkthrough video covering: frontend demo, all 5 tools working, code
      structure explanation, and your understanding of the task
- [ ] Push this repo to GitHub, add repo link + video to the submission form:
      https://forms.gle/XdvLNBJkbdVDGADM8

## Notes

- Interaction `sentiment` is both **user-selectable** (radio buttons in the form) and
  **AI-inferred** (via `analyze_sentiment` / extraction inside `log_interaction`) — matching the
  "Observed/Inferred HCP Sentiment" field in the mockup.
- `ai_suggested_followups` (from `suggest_followup`) render as clickable chips under Follow-up
  Actions in the form, matching the mockup's "AI Suggested Follow-ups" list.
- This is an assignment/demo build: tables are created via `Base.metadata.create_all` rather than
  Alembic migrations, and auth is intentionally out of scope.
