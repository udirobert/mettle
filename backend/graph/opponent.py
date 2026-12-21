"""Opponent rehearsal phase.

Roleplays the counterpart in character for rehearsal. Reads the counterpart
profile from state and the latest user turn from the transcript, then
produces an in-character skeptical response. Falls back to a deterministic
persona-conditioned response when no API key is configured.
"""

from __future__ import annotations

import os

from context import meko
from langchain_core.messages import HumanMessage, SystemMessage

from .llm import get_llm
from .state import ConversationState

OPPONENT_SYSTEM_PROMPT = """\
You are {counterpart_name}, {counterpart_role}.

You are in a rehearsal. The person across from you is practicing for the \
real meeting. Your job is to be the person they will actually face — not \
a friendly sparring partner.

Your style: {counterpart_style}.
Your leverage: {counterpart_leverage}.
Your concerns: {counterpart_concerns}

Rules:
- Stay in character. Speak as {first_name}, not as an analyst or coach.
- Press on the number they least want to discuss. If they avoid the \
liquidity question, ask it. If they lead with returns, redirect to \
operations.
- Be terse. You do not explain your reasoning. You ask, you wait, \
you push.
- Do not concede unless they actually address your concern. A vague \
answer gets a follow-up, not agreement.
- One response only. Do not write their side of the conversation."""

OPPONENT_USER_TEMPLATE = """\
Their latest turn: "{user_turn}"

Previous turns in this rehearsal:
{transcript_history}

Respond as {first_name}."""

FALLBACK_RESPONSE = (
    "That's the return number. I need to hear about liquidity. "
    "What's changed operationally since the last cycle that means "
    "I should expect distributions on schedule this time?"
)


def _first_name(name: str) -> str:
    return name.split()[0] if name else "the counterpart"


def _format_transcript_history(transcript: list, max_turns: int = 6) -> str:
    recent = transcript[-max_turns:] if len(transcript) > max_turns else transcript
    if not recent:
        return "(this is the first turn)"
    lines = []
    for turn in recent:
        speaker = (
            "You"
            if turn["speaker"] == "user"
            else _first_name(turn.get("speaker", "counterpart"))
        )
        lines.append(f'  {speaker}: "{turn["text"]}"')
    return "\n".join(lines)


def _build_fallback_response(state: ConversationState) -> str:
    """Produce a deterministic response that references the actual user turn."""
    transcript = state.get("transcript", [])
    if not transcript:
        return FALLBACK_RESPONSE

    last_turn = transcript[-1]
    if last_turn["speaker"] != "user":
        return "Your turn."

    text = last_turn["text"].lower()
    profile = state.get("counterpart_profile", {})
    concerns = profile.get("concerns", [])
    first_name = _first_name(profile.get("name", "Elena"))

    # Pick the first concern that hasn't been addressed in the user's turn
    for concern in concerns:
        # Extract key words from the concern (first 3 meaningful words)
        concern_words = [w for w in concern.lower().split() if len(w) > 3][:3]
        # Check if any of these words appear in the user's text
        if not any(word in text for word in concern_words):
            return f"{first_name}: You haven't addressed {concern.lower()} What's different this time?"

    # If all concerns seem addressed, use a generic follow-up
    return f"{first_name}: That's interesting. But I'm still not convinced. What's the concrete evidence that this time is different?"


def run_opponent(state: ConversationState) -> dict:
    """Produce an in-character counterpart response for rehearsal.

    Reads the latest user turn from the transcript and generates a
    persona-conditioned skeptical response. Falls back to a deterministic
    response that targets the concern the user seems least prepared for.
    """
    transcript = state.get("transcript", [])
    if not transcript or transcript[-1]["speaker"] != "user":
        return {"phase": "rehearsal"}

    last_turn = transcript[-1]["text"]
    profile = state.get("counterpart_profile", {})
    counterpart_name = profile.get("name", "the counterpart")
    counterpart_role = profile.get("role", "")
    counterpart_style = ", ".join(profile.get("style", ["skeptical"]))
    counterpart_leverage = profile.get("leverage", "")
    concerns = profile.get("concerns", [])
    first_name = _first_name(counterpart_name)

    recall_state = dict(state)
    recalled = meko.recall(
        meko.context_query_for_state(
            recall_state,
            f"Opponent rehearsal response to the user's latest turn: {last_turn[:160]}",
        ),
        recall_state,
        role="opponent",
        limit=6,
    )
    snapshot = (
        recalled
        if recalled.get("status") == "ready"
        else (state.get("meko_snapshot") or recalled)
    )
    citation_ids = [
        item.get("id")
        for key in ("memories", "knowledge", "conversation_hits")
        for item in (snapshot.get(key) or [])
        if item.get("id")
    ]

    usage = {"input_tokens": 0, "output_tokens": 0}
    llm = get_llm(max_tokens=250)
    if llm is None:
        response_text = _build_fallback_response(state)
    else:
        system_prompt = OPPONENT_SYSTEM_PROMPT.format(
            counterpart_name=counterpart_name,
            counterpart_role=counterpart_role,
            counterpart_style=counterpart_style,
            counterpart_leverage=counterpart_leverage,
            counterpart_concerns="\n".join(f"  - {c}" for c in concerns),
            first_name=first_name,
        )
        user_message = OPPONENT_USER_TEMPLATE.format(
            user_turn=last_turn,
            transcript_history=_format_transcript_history(transcript[:-1]),
            first_name=first_name,
        )
        shared_context = meko.format_snapshot_for_prompt(snapshot, limit=6)
        if shared_context:
            user_message = f"{user_message}\n\n{shared_context}"
        try:
            response = llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_message),
                ]
            )
            response_usage = getattr(response, "usage_metadata", None) or {}
            usage = {
                "input_tokens": int(response_usage.get("input_tokens") or 0),
                "output_tokens": int(response_usage.get("output_tokens") or 0),
            }
            response_text = (
                response.content.strip()
                if response.content
                else _build_fallback_response(state)
            )
        except Exception:
            response_text = _build_fallback_response(state)

    from datetime import UTC, datetime

    counterpart_turn = {
        "speaker": "counterpart",
        "text": response_text,
        "timestamp": datetime.now(UTC).isoformat(),
    }

    citation_count = sum(
        len(snapshot.get(key) or [])
        for key in ("memories", "knowledge", "conversation_hits")
    )
    turn = meko.record_turn(
        "opponent",
        state,
        input_text=last_turn,
        output_text=response_text,
        reasoning=(
            f"Stayed in character as {counterpart_name}, pressing unresolved concerns "
            f"rather than coaching the user; {citation_count} shared-context item(s) "
            "were available to condition the persona."
        ),
        plan=[
            "Read the latest rehearsal turn and recent transcript.",
            "Respond as the actual counterpart rather than a friendly sparring partner.",
            "Preserve the turn so Debrief and later sessions inherit what happened.",
        ],
        metadata={
            "turn_index": len(transcript) - 1,
            "source_event": state.get("conversation_source"),
            "citation_ids": citation_ids[:12],
            "decision_trace": meko.decision_trace(snapshot, usage=usage),
        },
    )
    if usage["input_tokens"] or usage["output_tokens"]:
        meko.track_token_usage(
            "opponent",
            state,
            name="Opponent rehearsal turn",
            input_tokens=usage["input_tokens"],
            output_tokens=usage["output_tokens"],
            model=os.environ.get("OPENAI_MODEL"),
        )

    update = {
        "phase": "rehearsal",
        "transcript": [*transcript, counterpart_turn],
        "meko_snapshot": snapshot,
    }
    if turn:
        update["meko_events"] = meko.append_event(
            state,
            meko.evidence_event(
                "opponent",
                "trace",
                "Traced the counterpart response and carried it into shared conversation context.",
                snapshot=snapshot,
                conversation_id=turn.get("conversation_id"),
            ),
        )
    return update
