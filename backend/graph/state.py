"""Shared contract for every conversation phase.

Do not create mode-local state schemas. Coach writes context here, and the same
state is consumed by rehearsal, the live Wingman, and debrief.
"""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class TranscriptTurn(TypedDict):
    speaker: Literal["user", "counterpart", "system"]
    text: str
    timestamp: str


class Nudge(TypedDict):
    id: str
    kind: Literal["repetition", "long_monologue", "concession", "timing", "other"]
    message: str
    timestamp: str
    source_turn_index: int


class PerspectiveResult(TypedDict):
    """Raw output from one adversarial perspective in the Coach debate."""

    name: str  # "skeptic", "counterpart", "negotiator"
    analysis: str  # the perspective's full analysis text


class ContextSource(TypedDict):
    source_id: str
    provider: Literal[
        "gmail",
        "calendar",
        "outlook",
        "slack",
        "notion",
        "drive",
        "exa",
        "firecrawl",
        "tinyfish",
        "agentmail",
        "solari",
        "manual",
    ]
    title: str
    author: str | None
    timestamp: str | None
    url: str | None
    # Solari recorded browser session that gathered this source (replayable).
    replay_session_id: NotRequired[str | None]


class EvidenceClaim(TypedDict):
    claim: str
    source_ids: list[str]
    confidence: Literal["low", "medium", "high"]
    relevance: Literal[
        "stakes",
        "counterpart",
        "objection",
        "commitment",
        "number",
        "timeline",
        "market",
        "company",
        "person",
        "risk",
    ]
    # Where the evidence came from — drives UI provenance badges and keeps
    # private, public, remembered, and user-stated facts visibly separate.
    provenance: NotRequired[Literal["inbox", "paste", "web", "memory", "stated"]]
    # Citation (pinned contract — written by ingestion/research, rendered by the
    # claim list): the verbatim passage the claim rests on, where it lives, and
    # when it was read. All optional; absent on pasted/stated claims.
    quote: NotRequired[str]
    source_url: NotRequired[str]
    fetched_at: NotRequired[str]  # ISO-8601
    # Human-in-the-loop gate. Pending claims never reach Coach prompts.
    decision: NotRequired[Literal["pending", "approved", "rejected"]]


class DebriefCommitment(TypedDict):
    """A commitment surfaced in debrief, backed by a verbatim transcript line.

    `quote` must string-match text actually said in the conversation — a
    commitment with no verbatim support fails closed and is not listed here
    or written to counterpart memory.
    """

    text: str  # the debrief note (may be a summary)
    quote: str  # verbatim transcript line the commitment rests on
    speaker: str  # "You" or the counterpart label


class ScoutEvent(TypedDict):
    """One auditable action by the Scout agent, surfaced in the UI scout log."""

    ts: str
    actor: Literal["scout"]
    action: str  # e.g. "read_thread", "researched", "flagged_commitment"
    detail: str  # human-readable: "Read your thread with Dana — 9 claims"
    sources: NotRequired[list[str]]


class ContextBrief(TypedDict):
    status: Literal["empty", "draft", "approved", "rejected"]
    sources: list[ContextSource]
    claims: list[EvidenceClaim]
    counterpart_history: list[str]
    open_commitments: list[str]
    sensitive_redactions: list[str]
    user_approved_at: str | None


class MekoCitation(TypedDict):
    """One bounded piece of shared context returned by Meko."""

    kind: Literal["memory", "knowledge_base", "conversation"]
    id: str
    text: str
    score: NotRequired[float]
    distance: NotRequired[float]
    match_type: NotRequired[str]
    conversation_id: NotRequired[str]


class MekoContextSnapshot(TypedDict):
    """Latest recall result, kept small enough for AG-UI state sync."""

    status: Literal["disabled", "unavailable", "ready"]
    query: str
    memories: list[MekoCitation]
    knowledge: list[MekoCitation]
    conversation_hits: list[MekoCitation]
    captured_at: str
    reason: NotRequired[str]
    error: NotRequired[str]
    token_savings: NotRequired[dict | None]
    datapack_id: NotRequired[str]
    conversation_id: NotRequired[str]


class MekoContextEvent(TypedDict):
    """Explainability breadcrumb: which agent used or wrote shared context."""

    ts: str
    agent: str
    action: str
    detail: str
    citations: list[MekoCitation]
    artifact_hash: NotRequired[str]
    artifact_confirmed: NotRequired[bool]
    conversation_id: NotRequired[str]


class IfThenLine(TypedDict):
    """An implementation intention: when the counterpart does X, the user says Y."""

    trigger: str
    response: str


class CoachAnalysis(TypedDict):
    """Structured output from the Coach stress-test.

    Set during prep; the proactive Wingman reads blind_spots and likely_objections
    to calibrate nudge sensitivity during the live conversation.

    The multi-perspective debate runs three adversarial perspectives in parallel
    (Skeptic, Counterpart, Voss Negotiator), then synthesizes them into the
    structured fields below. The raw perspectives and surfaced disagreements
    are preserved so the UI can show the reasoning, not just the conclusion.
    """

    blind_spots: list[str]
    concrete_moves: list[str]
    likely_objections: list[str]
    opening_strategy: str
    # "If she says X → you say Y." Required for structured output (LangChain
    # can't convert NotRequired[list[TypedDict]]); readers still use .get().
    if_then: list[IfThenLine]
    perspectives: list[PerspectiveResult]
    disagreements: list[str]
    consensus: list[str]


class ConversationState(TypedDict):
    # Set during Coach and read by all downstream phases.
    scenario_id: str
    stakes: str
    counterpart_profile: dict[str, object]
    user_weak_points: list[str]

    # Live conversation data.
    transcript: list[TranscriptTurn]
    nudges_sent: list[Nudge]
    open_reactive_query: str | None

    # Phase control.
    phase: Literal["prep", "rehearsal", "live", "debrief"]

    # Integration fields. Keep these here rather than inventing a second mode state.
    awaiting_reactive_query: NotRequired[bool]
    reactive_reply: NotRequired[str | None]
    debrief_notes: NotRequired[list[str]]
    # Quote-backed commitments: only notes with a verbatim transcript line.
    debrief_commitments: NotRequired[list[DebriefCommitment]]

    # Coach analysis output — set during prep, read by Wingman for sensitivity.
    coach_analysis: NotRequired[CoachAnalysis]

    # Progressive council: perspectives land before synthesis so the UI can stage.
    # idle → debating → perspectives → ready
    coach_stage: NotRequired[Literal["idle", "debating", "perspectives", "ready"]]

    # Context ingestion — evidence brief from imported sources (Gmail, Calendar, etc.)
    context_brief: NotRequired[ContextBrief]

    # Scout agent — auditable log of pre-arrival agent work, surfaced in the UI.
    scout_log: NotRequired[list[ScoutEvent]]
    # The agent's own AgentMail address — the front door for forwarded threads.
    agent_inbox_address: NotRequired[str]
    # Pointer into Neon counterpart memory for repeat counterparts.
    counterpart_history_ref: NotRequired[str]

    # Meko shared-context layer: latest bounded recall plus a short trace of
    # which mode used or wrote shared memory. These are deliberately compact;
    # full artifacts and conversations stay in the Meko datapack.
    meko_snapshot: NotRequired[MekoContextSnapshot]
    meko_events: NotRequired[list[MekoContextEvent]]

    # Optional pre-fill text for the reactive Wingman quick-answer prompt.
    reactive_query_prefill: NotRequired[str | None]
    privacy_mode: NotRequired[Literal["private", "shared"]]
    conversation_source: NotRequired[Literal["rehearsal", "live"]]
    client_id: NotRequired[str]
