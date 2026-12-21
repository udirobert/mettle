"""Debrief phase.

Post-conversation synthesis: reads the full transcript, nudges sent, and
coach analysis to produce a structured debrief. Surfaces commitments made,
objections left unresolved, and concrete next actions. Falls back to a
deterministic summary when no API key is configured.
"""

from __future__ import annotations

import os
import re

from context import meko
from langchain_core.messages import HumanMessage, SystemMessage

from .llm import get_llm
from .state import ConversationState

DEBRIEF_SYSTEM_PROMPT = """\
You are a post-conversation analyst. A high-stakes meeting just ended. \
Your job is to turn the transcript into a structured debrief that the \
user can act on before the next touchpoint.

Rules:
- Be specific. Reference actual words from the transcript, not summaries.
- Separate commitments (things either side agreed to) from open objections \
(things raised but not resolved).
- Next actions must be concrete: who does what, by when if mentioned.
- Maximum 8 notes total. Prioritize the highest-leverage items.
- If a nudge was sent during the conversation, note whether the pattern \
it flagged was addressed or left open.
- Do not invent commitments or objections that are not in the transcript.
- For commitments, start with the actor and a commitment verb (for example
  "Dana committed..." or "You promised...") and reuse the exact words from the
  transcript where possible — unverifiable commitments are discarded downstream."""

DEBRIEF_USER_TEMPLATE = """\
Stakes: {stakes}
Counterpart: {counterpart_name}

Full transcript:
{transcript_text}

Nudges sent during conversation:
{nudges_text}

Coach prep notes (blind spots and likely objections):
{prep_text}

Produce a list of concise debrief notes. Each note should be one sentence \
capturing a commitment, an open objection, or a next action. Output 3-8 notes, \
one per line, no numbering or bullet prefixes."""

FALLBACK_NOTES = [
    "Review the transcript for any commitments made on either side and confirm them in writing.",
    "Identify objections that were raised but not fully resolved and prepare specific responses.",
    "Send a follow-up within 24 hours that names the ask explicitly and addresses the top concern.",
]


# Prompt budget: the tail of a long transcript is what matters for "what was
# just decided" — cap it rather than letting the prompt grow with conversation
# length. Commitment verification reads the full transcript from state, not
# this prompt, so nothing is lost to the check.
_TRANSCRIPT_PROMPT_MAX_CHARS = 6000


def _format_transcript(transcript: list) -> str:
    if not transcript:
        return "(no turns captured)"
    lines = []
    for turn in transcript:
        speaker = (
            "You" if turn["speaker"] == "user" else turn.get("speaker", "Counterpart")
        )
        lines.append(f"  {speaker}: {turn['text']}")
    text = "\n".join(lines)
    if len(text) > _TRANSCRIPT_PROMPT_MAX_CHARS:
        text = "(earlier turns omitted)\n" + text[-_TRANSCRIPT_PROMPT_MAX_CHARS:]
    return text


def _format_nudges(nudges: list) -> str:
    if not nudges:
        return "(none)"
    return "; ".join(f"{n['kind'].replace('_', ' ')}: {n['message']}" for n in nudges)


def _format_prep(analysis: dict) -> str:
    if not analysis:
        return "(no prep notes)"
    parts = []
    if analysis.get("blind_spots"):
        parts.append("Blind spots: " + "; ".join(analysis["blind_spots"]))
    if analysis.get("likely_objections"):
        parts.append("Likely objections: " + "; ".join(analysis["likely_objections"]))
    return "\n".join(parts) if parts else "(no prep notes)"


def _build_deterministic_notes(state: ConversationState) -> list[str]:
    """Extract basic debrief notes from the transcript without an LLM."""
    transcript = state.get("transcript", [])
    nudges = state.get("nudges_sent", [])
    profile = state.get("counterpart_profile", {})
    concerns = profile.get("concerns", [])

    notes: list[str] = []

    counterpart_turns = [t for t in transcript if t["speaker"] != "user"]
    user_turns = [t for t in transcript if t["speaker"] == "user"]

    # Commitments matter too much to depend on an LLM being available. Surface
    # the verbatim commitment-shaped sentences themselves; the downstream
    # verifier still requires the same verbatim transcript evidence before any
    # durable memory write, so this extraction cannot bypass the fail-closed gate.
    counterpart_label = str(profile.get("name") or "Counterpart")
    seen_commitments: set[str] = set()
    for turn in transcript:
        speaker = "You" if turn.get("speaker") == "user" else counterpart_label
        for sentence in _SENTENCE_END.split(str(turn.get("text") or "")):
            text = sentence.strip()
            key = text.lower()
            if (
                text
                and key not in seen_commitments
                and _is_explicit_commitment_sentence(text)
            ):
                notes.append(f'{speaker} committed: "{text}"')
                seen_commitments.add(key)
            if len(seen_commitments) >= 2:
                break
        if len(seen_commitments) >= 2:
            break

    if counterpart_turns:
        last_counterpart = counterpart_turns[-1]
        notes.append(
            f"Last thing {profile.get('name', 'the counterpart')} said: "
            f'"{last_counterpart["text"][:120]}"'
        )

    concession_nudges = [n for n in nudges if n["kind"] == "concession"]
    if concession_nudges:
        notes.append(
            f"{len(concession_nudges)} commitment(s) flagged during conversation — "
            "confirm or qualify in follow-up."
        )

    if concerns and user_turns:
        all_user_text = " ".join(t["text"].lower() for t in user_turns)
        unaddressed = [
            c
            for c in concerns
            if not any(word in all_user_text for word in c.lower().split()[:3])
        ]
        if unaddressed:
            notes.append(f"Potentially unaddressed: {unaddressed[0]}")

    if not notes:
        notes = list(FALLBACK_NOTES)
    else:
        notes.append("Send a follow-up within 24 hours that names the ask explicitly.")

    return notes


_COMMITMENT_MARKERS = (
    "commit",
    "agreed",
    "promise",
    "will ",
    "by friday",
    "by monday",
    "by tuesday",
    "by wednesday",
    "by thursday",
    "send ",
    "follow up",
    "follow-up",
    "owe",
    "deliver",
    "within 24 hours",
)

_UNCERTAIN_COMMITMENT_WORDS = re.compile(
    r"\b(?:if|might|could|should|may|try|hope|perhaps|probably|thinking|planning)\b"
)


def _is_explicit_commitment_sentence(text: str) -> bool:
    lower = text.strip().lower()
    if not lower or "?" in lower or _UNCERTAIN_COMMITMENT_WORDS.search(lower):
        return False
    future = re.search(r"\b(?:i|we)(?:'ll|\s+(?:will|shall))\b", lower)
    promise = re.search(
        r"\b(?:i|we)\s+(?:promise|promised|commit|committed|agree|agreed)\b",
        lower,
    )
    return bool(future or promise)


_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "that",
        "this",
        "with",
        "from",
        "will",
        "have",
        "has",
        "you",
        "your",
        "they",
        "them",
        "what",
        "when",
        "about",
        "into",
        "before",
        "after",
        "would",
        "could",
        "should",
        "there",
        "their",
    }
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _content_words(text: str) -> set[str]:
    """Meaningful words used to match a note back to the line that supports it."""
    return {
        word
        for word in re.findall(r"[a-z0-9']+", text.lower())
        if len(word) >= 4 and word not in _STOPWORDS
    }


def _transcript_sentences(transcript: list, counterpart_name: str) -> list[dict]:
    """Verbatim transcript sentences with their speaker label."""
    sentences: list[dict] = []
    for turn in transcript:
        speaker = (
            "You"
            if turn.get("speaker") == "user"
            else counterpart_name or str(turn.get("speaker") or "Counterpart")
        )
        for sentence in _SENTENCE_END.split(str(turn.get("text") or "")):
            text = sentence.strip()
            if text:
                sentences.append({"text": text, "speaker": speaker})
    return sentences


def _normalized_label(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _commitment_actor(note: str) -> str:
    lower = note.strip().lower()
    match = re.match(r"^(.+?)\s+(?:committed|agreed|promised)\b", lower)
    if match is None:
        match = re.match(r"^(.+?)\s+(?:will|shall)\b", lower)
    if match is None:
        return ""
    actor = match.group(1).strip(" :.-")
    if not actor:
        return ""
    first = actor.split()[0]
    if first in {"the", "a", "an", "no", "none"}:
        return ""
    if any(
        term in actor for term in ("commitment", "follow-up", "next step", "objection")
    ):
        return ""
    return actor


def _canonical_actor(actor: str, counterpart_name: str) -> str:
    normalized = _normalized_label(actor)
    if normalized in {"you", "i", "we"}:
        return "you"
    counterpart = _normalized_label(counterpart_name)
    if counterpart and (
        normalized == counterpart
        or normalized in counterpart
        or counterpart in normalized
    ):
        return counterpart
    return normalized


def _commitment_quotes(
    notes: list[str], transcript: list, counterpart_name: str
) -> list[dict]:
    """Match each commitment-shaped note to the verbatim transcript line that
    supports it.

    Fails closed: a commitment with no verbatim line is not returned here and
    is not written to counterpart memory — remembered commitments must be
    provable, not plausible.
    """
    candidates = [
        sentence
        for sentence in _transcript_sentences(transcript, counterpart_name)
        if any(marker in sentence["text"].lower() for marker in _COMMITMENT_MARKERS)
    ]
    verified: list[dict] = []
    for note in notes:
        actor = _commitment_actor(note)
        if not actor:
            continue
        note_actor = _canonical_actor(actor, counterpart_name)
        note_words = _content_words(note)
        best, best_score = None, 0
        for candidate in candidates:
            candidate_actor = _canonical_actor(
                str(candidate["speaker"]), counterpart_name
            )
            if candidate_actor != note_actor:
                continue
            candidate_words = _content_words(candidate["text"])
            overlap = len(note_words & candidate_words)
            coverage = overlap / max(1, len(candidate_words))
            direct = candidate["text"].lower() in note.lower()
            strong_overlap = (overlap >= 3 and coverage >= 0.5) or (
                overlap >= 2 and coverage >= 0.8
            )
            if not direct and not strong_overlap:
                continue
            score = overlap + (100 if direct else 0)
            if score > best_score:
                best, best_score = candidate, score
        if best is not None:
            verified.append(
                {"text": note, "quote": best["text"], "speaker": best["speaker"]}
            )
    return verified


def _is_commitment_note(note: str) -> bool:
    """Whether a debrief note reports a commitment made in the conversation.

    Imperative follow-up advice ("Send a follow-up…") is not a commitment even
    though it contains commitment-ish words. Treating it as one lets a generic
    recommendation bind itself to any transcript line sharing "within 24 hours".
    """
    lower = note.strip().lower()
    if not lower:
        return False
    if lower.startswith("last thing "):
        return False
    if lower.startswith(
        (
            "send ",
            "follow ",
            "review ",
            "identify ",
            "confirm ",
            "prepare ",
            "ask ",
            "schedule ",
        )
    ):
        return False
    if re.search(
        r"\b(?:no|without|unverified|potential|possible)\b.{0,40}\bcommit", lower
    ):
        return False
    return bool(_commitment_actor(lower))


def _split_notes_for_memory(notes: list[str]) -> tuple[list[str], list[str]]:
    """Split debrief notes into (commitments, other notes) for memory.

    Conservative heuristic — only notes reporting commitments made in the
    conversation are persisted as commitments, so history_to_claims can later
    surface them as "You previously committed…" memory claims.
    """
    commitments = [note for note in notes if _is_commitment_note(note)]
    rest = [note for note in notes if note not in commitments]
    return commitments, rest


def _commitment_core(text: str) -> str:
    """Strip deterministic note scaffolding without rewriting the evidence."""
    match = re.fullmatch(r'(?:You|.+?) committed: "(.*)"', text.strip(), re.DOTALL)
    return match.group(1).strip() if match else text.strip()


def _is_memory_worthy_lesson(note: str) -> bool:
    lower = note.strip().lower()
    if not lower or lower.startswith("last thing "):
        return False
    if "commitment(s) flagged" in lower:
        return False
    return not lower.startswith(
        (
            "send ",
            "follow ",
            "review ",
            "identify ",
            "confirm ",
            "prepare ",
            "ask ",
            "schedule ",
        )
    )


def _record_debrief_in_meko(
    state: ConversationState,
    *,
    notes: list[str],
    verified: list[dict],
    other_notes: list[str],
    unverified: list[str],
    usage: dict[str, int],
) -> dict:
    """Persist debrief outcomes, the report artifact, and the decision trace.

    Quote-verified commitments become focused shared memories. Unverified notes
    remain visible in the debrief but are not promoted to commitment memory —
    the same fail-closed rule as the local product store.
    """
    if not meko.enabled():
        return {}

    profile = state.get("counterpart_profile", {})
    counterpart = str(profile.get("name") or "the counterpart")
    source = str(state.get("conversation_source") or "conversation")
    facts: list[dict] = []
    source_phrase = (
        "in this conversation"
        if source in {"", "conversation"}
        else f"in a {source} conversation"
    )
    for item in verified:
        core = _commitment_core(str(item["text"]))
        speaker_is_counterpart = _normalized_label(
            str(item["speaker"])
        ) == _normalized_label(counterpart)
        location = (
            source_phrase
            if speaker_is_counterpart
            else f"{source_phrase} with {counterpart}"
        )
        facts.append(
            {
                "text": (
                    f"{item['speaker']} committed {location}: "
                    f'{core} Evidence quote: "{item["quote"]}"'
                ),
                "kind": "commitment",
                "metadata": {
                    "speaker": item["speaker"],
                    "quote": item["quote"],
                    "source_event": source,
                    "verified": True,
                },
            }
        )

    # Debrief lessons are useful context for the next conversation, but remain
    # plainly labeled as lessons rather than verified commitments.
    memory_worthy_notes = [
        note for note in (other_notes + unverified) if _is_memory_worthy_lesson(note)
    ]
    for note in memory_worthy_notes[:5]:
        facts.append(
            {
                "text": f"Debrief lesson {source_phrase} with {counterpart}: {note}",
                "kind": "debrief_lesson",
                "metadata": {"source_event": source, "verified": False},
            }
        )
    written_facts = meko.remember_facts("debrief", state, facts)
    memory_ids = [item["id"] for item in written_facts if item.get("id")]

    report_lines = [
        "# Mettle debrief",
        "",
        f"Scenario: `{state.get('scenario_id') or 'conversation'}`",
        f"Counterpart: {counterpart}",
        f"Source: {source}",
        "",
        "## Notes",
        *[f"- {note}" for note in notes],
        "",
        "## Quote-verified commitments",
    ]
    if verified:
        report_lines.extend(
            f"- {item['text']}\n  - Evidence: “{item['quote']}” — {item['speaker']}"
            for item in verified
        )
    else:
        report_lines.append("- None verified against the transcript.")
    report = "\n".join(report_lines) + "\n"
    artifact = meko.put_artifact(
        "debrief",
        state,
        filename=f"debrief-{meko.scenario_key_for_state(state)}.md",
        content=report.encode(),
        content_type="text/markdown",
    )

    turn = meko.record_turn(
        "debrief",
        state,
        input_text=(
            f"Debrief the {source} conversation with {counterpart}."
            if source not in {"", "conversation"}
            else f"Debrief this conversation with {counterpart}."
        ),
        output_text="\n".join(f"- {note}" for note in notes),
        reasoning=(
            f"The debrief separated open lessons from commitments and kept only "
            f"{len(verified)} commitment(s) backed by verbatim transcript quotes. "
            "Those verified outcomes are what later agents may treat as durable memory."
        ),
        plan=[
            "Extract commitments, objections, and next actions from the transcript.",
            "Verify every commitment-shaped note against a verbatim quote.",
            "Write verified outcomes and the debrief report into shared memory.",
        ],
        metadata={
            "memory_ids": memory_ids,
            "commitment_count": len(verified),
            "artifact_hash": (artifact or {}).get("content_hash"),
            "source_event": source,
            "decision_trace": meko.decision_trace(
                state.get("meko_snapshot") or {},
                usage=usage,
                artifact=artifact,
                memory_ids=memory_ids,
            ),
        },
    )

    if usage["input_tokens"] or usage["output_tokens"]:
        meko.track_token_usage(
            "debrief",
            state,
            name="Debrief synthesis",
            input_tokens=usage["input_tokens"],
            output_tokens=usage["output_tokens"],
            model=os.environ.get("OPENAI_MODEL"),
            message_id=(turn or {}).get("result", {}).get("message_id")
            if isinstance((turn or {}).get("result"), dict)
            else None,
        )

    detail = (
        f"Stored {len(verified)} verified commitment(s), {len(memory_worthy_notes[:5])} "
        "debrief lesson(s), the report artifact, and the decision trace."
    )
    events = meko.append_event(
        state,
        meko.evidence_event(
            "debrief",
            "memory+artifact+trace",
            detail,
            artifact=artifact,
            conversation_id=(turn or {}).get("conversation_id"),
        ),
    )

    audit = meko.build_audit_report({**state, "meko_events": events})
    if audit and (audit.get("artifact") or {}).get("content_hash"):
        events = meko.append_event(
            {"meko_events": events},
            meko.evidence_event(
                "debrief",
                "audit",
                "Generated the judge-readable audit report from live datapack trace data.",
                artifact=audit["artifact"],
                conversation_id=(turn or {}).get("conversation_id"),
            ),
        )
    return {"meko_events": events}


def run_debrief(state: ConversationState) -> dict:
    """Summarize commitments, unanswered objections, and next actions.

    Reads the full transcript, nudges, and coach analysis to produce a
    structured debrief. Falls back to deterministic extraction when no
    API key is configured.
    """
    transcript = state.get("transcript", [])

    if not transcript:
        return {
            "phase": "debrief",
            "debrief_notes": [
                "No transcript turns were captured. Review your notes and record "
                "commitments and open items before they fade.",
            ],
        }

    usage = {"input_tokens": 0, "output_tokens": 0}
    llm = get_llm(max_tokens=600)
    if llm is None:
        notes = _build_deterministic_notes(state)
    else:
        profile = state.get("counterpart_profile", {})
        analysis = state.get("coach_analysis", {})

        user_message = DEBRIEF_USER_TEMPLATE.format(
            stakes=state.get("stakes", "(unknown)"),
            counterpart_name=profile.get("name", "the counterpart"),
            transcript_text=_format_transcript(transcript),
            nudges_text=_format_nudges(state.get("nudges_sent", [])),
            prep_text=_format_prep(analysis),
        )

        try:
            response = llm.invoke(
                [
                    SystemMessage(content=DEBRIEF_SYSTEM_PROMPT),
                    HumanMessage(content=user_message),
                ]
            )
            response_usage = getattr(response, "usage_metadata", None) or {}
            usage = {
                "input_tokens": int(response_usage.get("input_tokens") or 0),
                "output_tokens": int(response_usage.get("output_tokens") or 0),
            }
            raw = response.content.strip() if response.content else ""
            if raw:
                notes = [line.strip() for line in raw.splitlines() if line.strip()]
            else:
                notes = _build_deterministic_notes(state)
        except Exception:
            notes = _build_deterministic_notes(state)

    # Quote-backed commitments: a commitment survives only when a verbatim
    # transcript line supports it. Unverified commitment-shaped notes still
    # appear in debrief_notes, but not as commitments — and never in memory.
    profile = state.get("counterpart_profile", {})
    counterpart_name = str(profile.get("name") or "")
    commitment_notes, other_notes = _split_notes_for_memory(notes)
    verified = _commitment_quotes(commitment_notes, transcript, counterpart_name)
    verified_texts = {item["text"] for item in verified}
    unverified = [note for note in commitment_notes if note not in verified_texts]

    result: dict = {
        "phase": "debrief",
        "debrief_notes": notes,
        "debrief_commitments": verified,
    }

    # Counterpart memory: debrief notes persist so the next conversation with
    # this person starts from history, not zero. No-op without a database.
    if counterpart_name:
        try:
            from context.memory import record_debrief

            owner_id = state.get("client_id")
            kwargs: dict = {
                "organization": str(profile.get("organization") or "") or None,
                "commitments": [item["text"] for item in verified],
                "notes": other_notes + unverified,
                "source_event": state.get("conversation_source"),
            }
            if owner_id:
                kwargs["owner_id"] = owner_id
            ref = record_debrief(counterpart_name, **kwargs)
            if ref:
                result["counterpart_history_ref"] = ref
        except Exception:
            pass

    result.update(
        _record_debrief_in_meko(
            state,
            notes=notes,
            verified=verified,
            other_notes=other_notes,
            unverified=unverified,
            usage=usage,
        )
    )
    return result
