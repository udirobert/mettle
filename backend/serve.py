"""Standalone AG-UI server for the Mettle LangGraph backend.

WebMCP endpoints expose the four conversation phases as stateless,
browser-agent-callable tools. They reuse the same graph functions as
CopilotKit/AG-UI but return plain JSON instead of streaming events.
"""

from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager

import uvicorn
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from context import agentmail_client, meko, memory, research_client, ysql_audit
from context.ingestion import import_from_inbox
from copilotkit import LangGraphAGUIAgent
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from graph.checkpoint import create_checkpointer
from graph.coach import run_coach
from graph.context import extract_brief_from_paste
from graph.debrief import run_debrief
from graph.graph import build_graph
from graph.opponent import run_opponent
from graph.scenarios import load_scenario
from graph.state import ConversationState
from graph.wingman_reactive import answer_reactive_query
from pydantic import BaseModel, Field
from research import solari as research
from server_config import allowed_origins

# Load the repo-root .env before anything reads os.environ — without this
# every service (Neon, Exa, AgentMail) silently degrades in local dev.
load_dotenv()

checkpointer, close_checkpointer = create_checkpointer()
graph = build_graph(checkpointer=checkpointer)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Close the Postgres connection cleanly when the agent process stops."""
    try:
        yield
    finally:
        close_checkpointer()


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


class ExtractContextRequest(BaseModel):
    text: str
    counterpart_name: str = Field(default="Elena Park")


class WebMCPExtractRequest(BaseModel):
    text: str
    counterpart_name: str = Field(default="Elena Park")


class WebMCPStateRequest(BaseModel):
    scenario_id: str = Field(default="lp_renewal")
    transcript: list = Field(default_factory=list)
    nudges_sent: list = Field(default_factory=list)
    coach_analysis: dict | None = Field(default=None)
    context_brief: dict | None = Field(default=None)
    open_reactive_query: str = Field(default="")
    user_weak_points: list = Field(default_factory=list)


@app.post("/extract-context")
async def extract_context(body: ExtractContextRequest) -> dict:
    """Deterministic paste → draft evidence brief. Approval happens in the UI."""
    return extract_brief_from_paste(
        body.text,
        counterpart_name=body.counterpart_name,
    )


class ResearchRequest(BaseModel):
    topic: str
    counterpart_name: str | None = Field(default=None)
    organization: str | None = Field(default=None)


class SolariResearchRequest(BaseModel):
    urls: list[str] = Field(default_factory=list, max_length=research.MAX_URLS)


class MekoReplayRequest(BaseModel):
    scenario_id: str = Field(default="conversation", max_length=80)
    counterpart_profile: dict = Field(default_factory=dict)
    limit: int = Field(default=50, ge=1, le=50)


class MekoArtifactRequest(BaseModel):
    content_hash: str = Field(min_length=64, max_length=64, pattern="^[a-fA-F0-9]{64}$")
    conversation_id: str | None = Field(default=None, max_length=80)
    scenario_id: str = Field(default="conversation", max_length=80)
    counterpart_profile: dict = Field(default_factory=dict)


class MekoPromotionRequest(BaseModel):
    memory_id: str = Field(min_length=36, max_length=36)
    approved: bool = False
    reviewer: str = Field(default="ContextCon judge", max_length=80)
    scenario_id: str = Field(default="conversation", max_length=80)
    counterpart_profile: dict = Field(default_factory=dict)


class MemoRequest(BaseModel):
    to: str
    subject: str = Field(default="Your Mettle debrief")
    notes: list[str] = Field(default_factory=list)


@app.post("/context/import")
async def context_import(
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Pull the agent's own inbox → draft event + evidence brief.

    All claims arrive decision=pending with provenance labels; the HITL
    keep/reject gate decides what reaches Coach. Degrades to the bundled
    seed thread when the inbox is unconfigured — never 500s.
    """
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    return import_from_inbox(owner_id=owner_id) if owner_id else import_from_inbox()


@app.post("/context/research")
async def context_research(body: ResearchRequest) -> dict:
    """Scoped Exa research → provenance="web" claims for the same gate."""
    return research_client.research(
        body.topic,
        counterpart_name=body.counterpart_name,
        organization=body.organization,
    )


@app.post("/debrief/memo")
async def debrief_memo(body: MemoRequest) -> dict:
    """Email the debrief memo to the user from the agent's own address."""
    text = "\n".join(f"• {note}" for note in body.notes) or "Debrief complete."
    sent = agentmail_client.send_memo(to=body.to, subject=body.subject, text=text)
    if sent is None:
        return {
            "sent": False,
            "degraded": True,
            "reason": "AGENTMAIL_API_KEY not set or send failed",
        }
    return {"sent": True, **sent}


@app.get("/research/status")
async def research_status() -> dict:
    return {"available": research.is_configured(), "max_urls": research.MAX_URLS}


@app.post("/meko/status")
async def meko_status() -> dict:
    """Report whether the shared Meko context layer is configured and reachable."""
    return meko.status()


@app.post("/meko/replay")
async def meko_replay(
    body: MekoReplayRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Replay the bounded cross-agent decision trace for one counterpart.

    This is a read model over Meko's stored conversations. It gives judges and
    users a chronological input → reasoning → output view without exposing a
    second write path or requiring them to inspect raw Langfuse rows.
    """
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    state = {
        "client_id": owner_id or "demo",
        "scenario_id": body.scenario_id,
        "counterpart_profile": body.counterpart_profile,
    }
    return meko.trace_replay(state, limit=body.limit)


@app.post("/meko/artifact")
async def meko_artifact(
    body: MekoArtifactRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Read back and locally verify one hash-addressed Meko artifact."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    state = {
        "client_id": owner_id or "demo",
        "scenario_id": body.scenario_id,
        "counterpart_profile": body.counterpart_profile,
    }
    artifact = meko.get_artifact(
        state,
        body.content_hash,
        conversation_id=body.conversation_id,
    )
    if artifact is None:
        return {"found": False, "degraded": True, "reason": "artifact unavailable"}
    return {"found": True, "artifact": artifact}


def _meko_request_state(
    body: MekoReplayRequest | MekoArtifactRequest | MekoPromotionRequest,
    owner_id: str | None,
) -> dict:
    return {
        "client_id": owner_id or "demo",
        "scenario_id": body.scenario_id,
        "counterpart_profile": body.counterpart_profile,
    }


@app.post("/meko/audit")
async def meko_audit(
    body: MekoReplayRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Generate a hash-addressed audit report artifact from live trace data."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    audit = meko.build_audit_report(_meko_request_state(body, owner_id))
    if audit is None:
        return {"generated": False, "degraded": True, "reason": "audit unavailable"}
    return {"generated": True, **audit}


@app.post("/meko/ysql/sync")
async def meko_ysql_sync(
    body: MekoReplayRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Sync the synthetic Meko replay into the owner-gated YSQL audit index."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    state = _meko_request_state(body, owner_id)
    replay = meko.trace_replay(state, limit=body.limit)
    sync = ysql_audit.sync_replay(replay)
    evidence = ysql_audit.evidence_summary(
        owner_scope=owner_id or "demo",
        scenario_id=meko.scenario_key_for_state(state),
        counterpart_key=meko.counterpart_key_for_state(state),
    )
    return {"sync": sync, "evidence": evidence}


@app.post("/meko/ysql/evidence")
async def meko_ysql_evidence(
    body: MekoReplayRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Read bounded fixed-query evidence from the YSQL audit index."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    state = _meko_request_state(body, owner_id)
    return ysql_audit.evidence_summary(
        owner_scope=owner_id or "demo",
        scenario_id=meko.scenario_key_for_state(state),
        counterpart_key=meko.counterpart_key_for_state(state),
    )


@app.post("/meko/learnings")
async def meko_learnings(
    body: MekoReplayRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """List bounded synthetic lessons waiting for explicit human promotion."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    state = _meko_request_state(body, owner_id)
    rows = meko.list_learning_memories(state, limit=30)
    if rows is None:
        return {"status": "unavailable", "learnings": []}
    profile = body.counterpart_profile or {}
    name = str(profile.get("name") or "")
    candidates = []
    for row in rows:
        text = str(row.get("data") or row.get("memory") or row.get("text") or "")
        if not text.startswith("Debrief lesson"):
            continue
        if name and name not in text:
            continue
        candidates.append(
            {
                "id": row.get("id"),
                "text": text[:500],
                "agent_id": row.get("agent_id"),
                "created_at": row.get("created_at"),
            }
        )
        if len(candidates) >= 5:
            break
    return {"status": "ready", "learnings": candidates}


@app.post("/meko/promote")
async def meko_promote(
    body: MekoPromotionRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Promote one reviewed synthetic lesson into collective memory."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    result = meko.promote_reviewed_memory(
        _meko_request_state(body, owner_id),
        body.memory_id,
        approved=body.approved,
        reviewer=body.reviewer,
    )
    if result is None:
        return {"promoted": False, "degraded": True, "reason": "promotion unavailable"}
    return result


@app.post("/meko/memory-ablation")
async def meko_memory_ablation(
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Run the fixed Wingman decision with and without shared memory.

    Both decision arms are ephemeral so repeated judge comparisons do not
    displace the canonical replay. The memory-off arm neither retrieves nor
    writes shared memory; the memory-on arm retrieves shared memory but does
    not write the comparison turn back. The comparison itself is stored once as
    a hash-addressed synthetic artifact so judges can inspect the causal
    evidence without trusting prose.
    """
    owner_id = memory.normalize_owner_id(x_mettle_client_id) or "demo"
    scenario = load_scenario("salary_review")
    query = "She says cash cannot move this cycle. What should I ask for instead of conceding?"
    transcript = [
        {
            "speaker": "counterpart",
            "text": "I hear the ask, but cash cannot move this cycle.",
            "timestamp": "2026-12-21T15:03:00Z",
        }
    ]
    base_state = {
        **scenario,
        "client_id": owner_id,
        "scenario_id": "salary_review",
        "transcript": transcript,
        "open_reactive_query": query,
        "phase": "live",
    }
    memory_on = answer_reactive_query({**base_state, "meko_ephemeral": True})
    memory_off = answer_reactive_query(
        {
            **base_state,
            "meko_memory_enabled": False,
            "meko_ephemeral": True,
        }
    )

    def arm_summary(result: dict) -> dict:
        snapshot = result.get("meko_snapshot") or {}
        return {
            "reply": result.get("reactive_reply"),
            "recall_status": snapshot.get("status"),
            "recall_reason": snapshot.get("reason"),
            "memory_count": len(snapshot.get("memories") or []),
            "knowledge_count": len(snapshot.get("knowledge") or []),
            "prior_turn_count": len(snapshot.get("conversation_hits") or []),
            "citation_ids": [
                item.get("id")
                for key in ("memories", "knowledge", "conversation_hits")
                for item in (snapshot.get(key) or [])
                if item.get("id")
            ][:12],
        }

    comparison = {
        "schema": "mettle.memory_ablation.v1",
        "query": query,
        "scenario_id": "salary_review",
        "memory_on": arm_summary(memory_on),
        "memory_off": arm_summary(memory_off),
        "causal_claim": (
            "The only intended difference is shared-memory retrieval; scenario, transcript, "
            "model, and prompt template are fixed. Both arms are ephemeral for decision "
            "writeback, and the memory-off arm additionally performs no retrieval."
        ),
    }
    artifact = meko.put_artifact(
        "wingman",
        base_state,
        filename="memory-ablation-salary-review.json",
        content=json.dumps(comparison, indent=2, sort_keys=True).encode(),
        content_type="application/json",
    )
    return {"status": "ready", **comparison, "artifact": artifact}


@app.post("/research")
async def run_research(body: SolariResearchRequest) -> dict:
    """Read user-named public pages in a recorded Solari session → draft brief."""
    if not research.normalize_urls(body.urls):
        raise HTTPException(status_code=422, detail="Add at least one http(s) URL.")
    try:
        return await research.research_public_pages(body.urls)
    except research.ResearchUnavailable as err:
        raise HTTPException(
            status_code=503, detail="Public research is not configured."
        ) from err


@app.get("/research/replay/{session_id}")
async def research_replay(session_id: str) -> Response:
    if not research.valid_session_id(session_id):
        raise HTTPException(status_code=404, detail="Unknown session")
    try:
        replay = await research.fetch_replay(session_id)
    except research.ResearchUnavailable as err:
        raise HTTPException(
            status_code=503, detail="Public research is not configured."
        ) from err
    if replay is None:
        raise HTTPException(status_code=404, detail="Replay not uploaded yet")
    return Response(content=replay, media_type="application/x-ndjson")


def _build_state(
    req: WebMCPStateRequest, owner_id: str | None = None
) -> ConversationState:
    scenario = load_scenario(req.scenario_id or "lp_renewal")
    state: ConversationState = {
        "scenario_id": scenario["scenario_id"],
        "stakes": scenario["stakes"],
        "counterpart_profile": scenario["counterpart_profile"],
        "user_weak_points": req.user_weak_points
        or scenario.get("user_weak_points", []),
        "transcript": req.transcript,
        "nudges_sent": req.nudges_sent,
        "open_reactive_query": req.open_reactive_query,
        "phase": "prep",
    }
    if owner_id:
        state["client_id"] = owner_id
    if req.coach_analysis:
        state["coach_analysis"] = req.coach_analysis  # type: ignore[typeddict-item]
    if req.context_brief:
        state["context_brief"] = req.context_brief  # type: ignore[typeddict-item]
    return state


@app.get("/webmcp/event")
async def webmcp_event(scenario_id: str = "lp_renewal") -> dict:
    """Return a high-stakes conversation scenario the agent can prepare for."""
    return load_scenario(scenario_id)


@app.post("/webmcp/extract")
async def webmcp_extract(body: WebMCPExtractRequest) -> dict:
    """Turn pasted correspondence into a draft evidence brief."""
    return extract_brief_from_paste(body.text, counterpart_name=body.counterpart_name)


@app.post("/webmcp/coach")
async def webmcp_coach(
    body: WebMCPStateRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Run the multi-perspective Coach debate and return the synthesis."""
    state = _build_state(body, memory.normalize_owner_id(x_mettle_client_id))
    result = run_coach(state)
    return {
        "coach_analysis": result.get("coach_analysis"),
        "coach_stage": result.get("coach_stage"),
        "counterpart_profile": result.get("counterpart_profile"),
        "stakes": result.get("stakes"),
    }


@app.post("/webmcp/opponent")
async def webmcp_opponent(
    body: WebMCPStateRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Generate an in-character counterpart response for the last user turn."""
    state = _build_state(body, memory.normalize_owner_id(x_mettle_client_id))
    state["phase"] = "rehearsal"  # type: ignore[typeddict-item]
    result = run_opponent(state)
    transcript = result.get("transcript", [])
    return {
        "response": transcript[-1]["text"] if transcript else "",
        "transcript": transcript,
    }


@app.post("/webmcp/wingman")
async def webmcp_wingman(
    body: WebMCPStateRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Answer a quick tactical question during a live conversation."""
    state = _build_state(body, memory.normalize_owner_id(x_mettle_client_id))
    state["open_reactive_query"] = body.open_reactive_query
    result = answer_reactive_query(state)
    return {"reply": result.get("reactive_reply")}


@app.post("/webmcp/debrief")
async def webmcp_debrief(
    body: WebMCPStateRequest,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Summarize commitments, open objections, and next actions."""
    state = _build_state(body, memory.normalize_owner_id(x_mettle_client_id))
    state["nudges_sent"] = body.nudges_sent
    result = run_debrief(state)
    return {"notes": result.get("debrief_notes", [])}


# --- Counterpart memory (pinned contract) -----------------------------------
# GET    /memory/{ref} -> { ref, found, degraded?, history? }
# DELETE /memory/{ref} -> { ref, deleted, degraded? }
# Always 200: an unconfigured database is `degraded: true`, never a 500.


def _merge_meko_history(
    history: dict | None, items: list[dict] | None, ref: str
) -> dict | None:
    """Present exact-match Meko memories through the existing memory panel shape."""
    if not items:
        return history
    merged = dict(
        history
        or {
            "ref": ref,
            "counterpart_name": ref,
            "commitments": [],
            "assumptions": [],
            "notes": [],
        }
    )
    for key in ("commitments", "assumptions", "notes"):
        merged[key] = list(merged.get(key) or [])
    for item in items:
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        key = (
            "commitments"
            if item.get("kind") == "commitment" and item.get("verified")
            else "notes"
        )
        if text not in merged[key]:
            merged[key].append(text)
    return merged


@app.get("/memory/{ref}")
async def memory_get(
    ref: str,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """What the agent remembers about a counterpart (ref = normalized name)."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    if not memory._database_url() and not meko.enabled():
        return {
            "ref": ref,
            "found": False,
            "degraded": True,
            "reason": "DATABASE_URL not set",
        }

    history = None
    if memory._database_url():
        history = (
            memory.get_history_by_ref(ref, owner_id=owner_id)
            if owner_id
            else memory.get_history_by_ref(ref)
        )

    meko_items = None
    if meko.enabled():
        meko_items = meko.memories_for_counterpart(
            {"client_id": owner_id or "", "counterpart_profile": {"name": ref}}, ref
        )

    history = _merge_meko_history(history, meko_items, memory.resolve_key(ref))
    if history is None:
        result = {"ref": memory.resolve_key(ref), "found": False}
        if meko.enabled():
            result["meko_degraded"] = meko_items is None
        return result

    result = {
        "ref": history.get("ref") or memory.resolve_key(ref),
        "found": True,
        "history": history,
    }
    if meko.enabled():
        result["meko"] = meko_items or []
        result["meko_degraded"] = meko_items is None
    return result


@app.delete("/memory/{ref}")
async def memory_forget(
    ref: str,
    x_mettle_client_id: str | None = Header(default=None),
) -> dict:
    """Forget everything remembered about a counterpart in every memory store."""
    owner_id = memory.normalize_owner_id(x_mettle_client_id)
    local_deleted: int | None = None
    if memory._database_url():
        local_deleted = (
            memory.forget(ref, owner_id=owner_id) if owner_id else memory.forget(ref)
        )

    meko_deleted: int | None = None
    if meko.enabled():
        meko_deleted = meko.forget_counterpart(
            {"client_id": owner_id or "", "counterpart_profile": {"name": ref}}, ref
        )

    if local_deleted is None and meko_deleted is None:
        reason = "memory unavailable"
        if not memory._database_url() and not meko.enabled():
            reason = "DATABASE_URL not set"
        return {
            "ref": memory.resolve_key(ref),
            "deleted": 0,
            "degraded": True,
            "reason": reason,
        }

    deleted = (local_deleted or 0) + (meko_deleted or 0)
    result = {"ref": memory.resolve_key(ref), "deleted": deleted}
    if meko.enabled():
        result["meko_deleted"] = meko_deleted
        result["meko_degraded"] = meko_deleted is None
    if memory._database_url() and local_deleted is None:
        result["local_degraded"] = True
    return result


add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="conversation_agent",
        description="Mettle high-stakes conversation agent",
        graph=graph,
    ),
    path="/",
)


if __name__ == "__main__":
    port = int(os.getenv("AGENT_PORT", "8123"))
    reload = os.getenv("METTLE_ENV", "development").lower() == "development"
    uvicorn.run("serve:app", host="0.0.0.0", port=port, reload=reload)
