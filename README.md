# Mettle

The personal agent for the conversations you can't afford to get wrong —
Scout, Coach, Opponent, Wingman, and Debrief.

Evidence enters via the agent's own inbox (forward a thread), paste, or
scenario fixtures → claim-level keep/reject → debate. The agent does its own
homework (Exa research), remembers your last hard conversation, and emails
you the debrief (AgentMail).

Demo wedge: a salary negotiation (`scenarios/salary_review.md`) — Coach and
Rehearse first; Live and Debrief as later rooms.

## Quick start

```bash
cd frontend
npm install
npm run install:agent   # uv sync in backend/
npm run dev
```

Next.js on `:3000`, agent backend on `:8123`. Copy `frontend/.env.example` to
`frontend/.env` and set provider keys.

Live: https://mettle-xi.vercel.app · WebMCP demo: `/webmcp` · ChatGPT MCP: `/mcp`

## Repo map

- `backend/` — LangGraph agent; `graph/state.py` is the shared state contract
- `scout/` — Mastra research agent (AG-UI); see `scout/README.md`
- `frontend/` — CopilotKit Next.js UI
- `docs/` — project docs

## Test

```bash
cd backend && uv run python -m pytest tests/ -q
cd frontend && npx tsc --noEmit && npm run build
```

## Docs

- Product vision — `docs/NORTH_STAR.md`
- Context ingestion — `docs/CONTEXT_INGESTION.md`
- ContextCon entry + benchmarks — `docs/CONTEXTCON.md`
- ChatGPT plugin — `docs/CHATGPT_PLUGIN_CONNECT.md` (+ `CHATGPT_PLUGIN_EVAL.md`, `CHATGPT_PLUGIN_PLAYBOOK.md`, `CHATGPT_PLUGIN_STARTER_PROMPTS.md`)
- WebMCP browser tools — `docs/WEBMCP.md`
- Deploy, architecture, status, known gaps — `docs/DEVELOPMENT.md`
- Keiki × Maritime programme — `docs/KEIKI_MARITIME.md`
