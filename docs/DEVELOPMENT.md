# Development notes

Architecture, deploy, status, and history for Mettle. The README stays short;
this is the deep reference.

## Repository map

- `backend/graph/state.py` is the shared LangGraph state contract. Both owners
  must add fields there, never in mode-local schemas.
- `backend/graph/opponent.py` and `backend/graph/wingman_reactive.py` belong to
  Person A.
- `backend/graph/coach.py`, `backend/graph/context.py`,
  `backend/graph/wingman_proactive.py`, `backend/graph/debrief.py`,
  `backend/context/` (AgentMail/Exa/memory ingestion), `backend/triggers/rules.py`,
  and `backend/voice/` belong to Person B. `/scout` (Mastra agent,
  AG-UI; see `scout/README.md`) also belongs to Person B.
- `scenarios/salary_review.md` is the lead demo scenario;
  `scenarios/lp_renewal.md` and the Fund III raise scenarios remain as contrast.
- `frontend/` is the CopilotKit Next.js surface. The workspace in
  `frontend/src/app/page.tsx` composes `CoachPanel`, `OpponentChat`,
  `WingmanSidePanel`, and `DebriefView` around a phase rail and signal desk.
  `frontend/src/hooks/use-conversation-state.ts` is the typed wrapper around
  CopilotKit's shared agent state and mirrors `state.py`.
- `frontend/src/components/coach-panel.tsx` — claim-level HITL + staged council
  (perspectives land, then agreed / split / move).
- `frontend/src/fixtures/salary-event.ts` — Dana salary-review default event;
  `lp-event.ts` stays as contrast.
- `frontend/src/lib/extract-evidence.ts` + `api/extract-context/` — paste-path
  claim extraction (agent `/extract-context` with local fallback).
- `frontend/src/components/nudge-card.tsx`, `a2ui-catalog.tsx`, and
  `a2ui-nudge-host.tsx` render the proactive nudge surface.

## Deploy

The production frontend is at `https://mettle-xi.vercel.app` and is linked to
this GitHub repository. Pushing to `main` autodeploys. The WebMCP demo page is at
`https://mettle-xi.vercel.app/webmcp`. The public ChatGPT MCP endpoint is at
`https://mettle-xi.vercel.app/mcp`.

### Backend

Current backend is deployed on Modal at `https://ungethe--mettle-agent.modal.run`.

```bash
modal deploy modal_app.py
```

`modal_app.py` expects three ordered secrets: `mettle-env` for the ordinary
product environment, `mettle-contextcon-env` for ContextCon-specific provider
overrides, and `mettle-contextcon-datapack` for the synthetic public demo
datapack pin. Keep ordinary production credentials in `mettle-env`; do not
overwrite that secret when changing only the judge-demo configuration.

The ContextCon audit implementation can also use `YSQL_AUDIT_DATABASE_URL` (or
`YUGABYTE_YSQL_URL`) for an owner-gated YugabyteDB/YSQL evidence index. Leave it
unset unless a secured durable YSQL endpoint exists; the public proof bundle is
in `docs/contextcon-demo-episode/ysql/` and ordinary user content is not copied
into a central SQL audit database.

Set `OPENAI_API_KEY` as a Modal secret if you want LLM-backed output; otherwise
the endpoints fall back to deterministic output. For Neon AI Gateway, also set
`OPENAI_BASE_URL` to `<NEON_AI_GATEWAY_BASE_URL>/v1` and `OPENAI_MODEL`
(e.g. `gpt-5-mini`), plus `DATABASE_URL` for the Postgres checkpointer. In
`.env`, quote the Neon URL (`DATABASE_URL="postgresql://…&…"`) — the `&` breaks
shell sourcing otherwise. For tool-calling agents (the Scout) use a Claude
model on the gateway; `gpt-5-mini` fails on multi-step tool runs there.

Scout (Mastra, `scout/`): `cd scout && NODE_ENV=development npm i --include=dev
&& npm run dev` serves on `:4111`. Needs `NEON_AI_GATEWAY_TOKEN` +
`NEON_AI_GATEWAY_BASE_URL` and/or `FEATHERLESS_API_KEY` in `scout/.env`.

Backend (Render):

```bash
render blueprint apply render.yaml
```

Set `OPENAI_API_KEY` and `CORS_ALLOWED_ORIGINS` in the Render dashboard. If no
OpenAI key is set, every endpoint falls back to deterministic output.

### Frontend (Vercel)

Pushing to `main` autodeploys to `mettle-xi.vercel.app`. In the Vercel project
dashboard, set `AGENT_URL` to the deployed backend URL (for example
`https://ungethe--mettle-agent.modal.run`). For local development, copy
`frontend/.env.example` to `frontend/.env` and leave `AGENT_URL` as
`http://localhost:8123`.

## Current scope

- **Done** — graph wiring, reactive interrupt, deterministic proactive triggers,
  LP renewal scenario loading, frontend phase-panel shells.
- **Done (Person B)** — multi-perspective Coach debate (Skeptic + Counterpart +
  Voss Negotiator → synthesis), staged across `coach_perspectives` →
  `coach_synthesize` so the UI can show the council forming. Proactive nudge
  enrichment (rules → LLM) with graceful fallback.
- **Done (Person A)** — reactive Wingman interrupt/answer + opponent roleplay +
  debrief.
- **Done (shared)** — kind-aware nudge cards, progressive disclosure across
  Coach / Rehearse / Live / Debrief (judgment first, inventory folded).
- **Done (Person B)** — paste-path evidence: extract claims, keep/reject per
  claim, debate only with kept claims; re-debate anytime.
- **Done (shared)** — follow-up memo from Debrief (`mailto` + copy) and
  shareable council split from Coach (copy / anonymized; no transcript).
- **Done (personal-agent reposition)** — Neon AI Gateway + Postgres, salary
  scenario, AgentMail inbox ingestion, Exa + Solari bounded URL research,
  Mastra Scout agent, debrief memo by email, counterpart memory with Forget,
  and remote ChatGPT `/mcp` (`meeting_brief`) + `/api/telemetry` scoreboard.
- **Stretch** — Executor MCP gateway, Assistant UI surfaces, Fly sprites,
  LiveKit voice. Additive — the demo is complete without them.
- **Product north star** — the personal agent for conversations you can't
  afford to get wrong. See `docs/NORTH_STAR.md` before making major frontend
  changes.

## Build order

1. **Done** — graph skeleton + state contract + scenario + frontend shells.
2. **Done (Person B)** — Coach stress-test + proactive nudge enrichment.
3. **Done (Person A)** — reactive Wingman + opponent roleplay + debrief.
4. **Done (shared)** — nudge surface + SignalDesk + reactive pre-fill.
5. **Done (Person B)** — multi-perspective Coach + paste claim-level HITL +
   progressive disclosure demo wedge.
6. **Done (hackathon reposition)** — Neon AI Gateway + Postgres envs → salary
   scenario → AgentMail inbox ingestion → Exa + Solari research → scout log +
   provenance → AgentMail debrief memo → Mastra Scout (AG-UI) → counterpart
   memory → ChatGPT `/mcp` plugin wedge & scoreboard telemetry.
7. **Stretch** — Executor MCP gateway, Assistant UI, Fly sprites, LiveKit.

## Known gaps

- **Scout agent (Mastra)** — built in `scout/`, streaming `scout_log` over
  AG-UI (Neon AI Gateway primary, Featherless fallback), registered in the
  CopilotKit runtime via `MastraAgent.getRemoteAgents`. A durable `briefing`
  workflow suspends for user approval on Neon-backed snapshots. The
  deterministic `POST /scout/run` remains the demo-safe fallback. See
  `scout/README.md`.
- **Counterpart memory** — `backend/context/meko.py` provides the shared
  cross-agent memory, knowledge, artifact, trace, and audit layer;
  `backend/context/memory.py` remains the local Neon counterpart store.
  `run_debrief` splits commitments from notes so remembered commitments surface
  as `provenance="memory"` claims.
- **A2UI action forwarding** — the "Get a reframe" action is handled locally in
  the UI. It is not yet forwarded to the agent as an `a2uiAction`.
- **LiveKit voice** — typed turns are the supported input path.

## Upstream

This project was bootstrapped from CopilotKit's maintained
`examples/integrations/langgraph-python` template. The legacy standalone
`coagents-starter` and `coagents-travel` repositories have been consolidated
into the CopilotKit examples monorepo.

## Virality (Nikita Bier playbook)

Council splits + debrief follow-up memos (`share-artifacts.ts`) are the shareable surface: "they agreed / they split / the move" reads like a Wrapped card for your negotiation. Run the shareable-content check (one card, one CTA back to a rehearsal), then a 48-hour test on memo-share copy before adding more surfaces.

## Programme: Keiki × Maritime

Accepted into the Keiki × Maritime programme (Oct 20 – Dec 1, 2026): build an always-on personal agent, reach 1,000 users in six weeks. Transparent user tracking starts at zero: [`docs/KEIKI_MARITIME.md`](./KEIKI_MARITIME.md).
