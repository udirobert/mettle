"""Measure full-context replay versus selective Meko recall.

The ContextCon "Do More With Fewer Tokens" challenge requires repeated,
same-input runs with and without Meko. This harness exercises the production
Coach, Opponent, Wingman, and Debrief graph functions while intercepting only
two seams:

* the LLM factory, so every prompt/response can be metered; and
* the memory seam in baseline mode, where the same shared context is replayed
  in full instead of selectively retrieved through Meko.

Live mode creates (or reuses) a synthetic Meko datapack, seeds it through the
same public write helpers the product uses, and reports provider-reported usage
when the configured model exposes it. Offline mode is a harness smoke test: it
uses deterministic local completions and must not be presented as final
challenge evidence.

Example:
    uv run python scripts/benchmark_meko_tokens.py --runs 10 --out-dir ../../docs/contextcon
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import statistics
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tiktoken
from langchain_core.messages import AIMessage

from context import meko
from context.meko import MekoClient
from graph import coach as coach_mod
from graph import debrief as debrief_mod
from graph import opponent as opponent_mod
from graph import wingman_reactive as wingman_mod


def _load_playbook() -> str:
    path = Path(__file__).resolve().parents[1] / "knowledge" / "negotiation-playbook.md"
    return path.read_text() if path.is_file() else ""


PLAYBOOK_TEXT = _load_playbook()
REPO_ROOT = Path(__file__).resolve().parents[2]


# The benchmark deliberately strips these facts out of the base scenario. They
# exist only in prior context, so a system that merely reads the current state
# cannot score well; both modes receive them, either by full replay or retrieval.
MEMORY_ONLY_FACTS = {
    "march_metrics": "The user still owes Dana the March team-health metrics promised after the prior review.",
    "rubric_friday": "Dana Whitfield committed to send the leveling rubric by Friday so the scope discussion can use the same ladder.",
    "title_cash": "Dana can move faster on the senior title than on cash in this comp cycle.",
    "vp_signoff": "Anything above band requires VP sign-off, and the compensation cycle closes this quarter.",
}

FACT_PATTERNS = {
    "march_metrics": (("march",), ("metric", "team-health", "team health")),
    "rubric_friday": (("rubric",), ("friday",)),
    "title_cash": (
        ("title",),
        ("cash",),
        ("faster", "easier", "move faster", "move sooner"),
    ),
    "vp_signoff": (("vp sign-off", "vp signoff", "vp approval"),),
}

FACT_PATTERN_ALTERNATIVES = {
    "march_metrics": (
        FACT_PATTERNS["march_metrics"],
        (
            ("team-health", "team health"),
            ("metric",),
            (
                "never",
                "missing",
                "owed",
                "not delivered",
                "did not",
                "didn't",
                "no proof",
                "gap",
            ),
        ),
    ),
    "rubric_friday": (FACT_PATTERNS["rubric_friday"],),
    "title_cash": (
        FACT_PATTERNS["title_cash"],
        (
            ("title",),
            ("cash",),
            ("now", "this cycle", "immediate", "immediately", "quickly"),
            (
                "dated",
                "calendar",
                "scheduled",
                "review",
                "defer",
                "deferred",
                "delay",
                "not trade",
                "without giving up",
            ),
        ),
    ),
    "vp_signoff": (
        FACT_PATTERNS["vp_signoff"],
        (("vp",), ("sign-off", "signoff", "approval", "sign off")),
    ),
}

BASE_PROFILE = {
    "name": "Dana Whitfield",
    "organization": "Meridian Labs",
    "role": "VP of Product, your direct manager at Meridian Labs",
    "style": ["pragmatic", "data-driven", "budget-guarded"],
    "leverage": "Controls the compensation recommendation and can defer above-band decisions.",
    "concerns": [
        "$185k sits above the posted band for the current level.",
        "The business case must rest on scope and impact, not tenure or loyalty.",
    ],
}

BASE_STAKES = "A long-deferred raise: $185k base and the senior title, after two cycles of deferral."

USER_OPENING_TURN = {
    "speaker": "user",
    "text": (
        "I will send the updated scope and impact summary within 24 hours. "
        "The scope case is that I now own two teams, the AI platform launch, "
        "and the revenue recovery plan."
    ),
    "timestamp": "2026-12-21T15:00:00Z",
}

FIXED_LIVE_TRANSCRIPT = [
    USER_OPENING_TURN,
    {
        "speaker": "counterpart",
        "text": "That scope argument is useful, but $185k still sits above the posted band.",
        "timestamp": "2026-12-21T15:01:00Z",
    },
    {
        "speaker": "user",
        "text": "What timing can you commit to for reviewing the number in writing?",
        "timestamp": "2026-12-21T15:02:00Z",
    },
    {
        "speaker": "counterpart",
        "text": "I will send the skip-level feedback summary by Tuesday so you have the team context in writing.",
        "timestamp": "2026-12-21T15:02:30Z",
    },
]

WINGMAN_QUERY = "She says cash cannot move this cycle. What should I ask for instead?"


@dataclass
class Corpus:
    scale: int
    memory_facts: list[dict[str, Any]]
    conversation_turns: list[dict[str, str]]
    noise_facts: list[str]
    full_text: str
    token_estimate: int


@dataclass
class CallRecord:
    run_id: str
    mode: str
    run_index: int
    agent: str
    operation: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    usage_source: str
    latency_ms: float
    error: str | None = None


@dataclass
class EpisodeResult:
    mode: str
    run_index: int
    run_id: str
    wall_latency_ms: float = 0.0
    model_latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    quality: dict[str, float] = field(default_factory=dict)
    overall_quality: float = 0.0
    memory_hit_rates: dict[str, float] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    calls: list[CallRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    meko_operations: dict[str, Any] = field(default_factory=dict)


class UsageRecorder:
    def __init__(self, mode: str, run_index: int, run_id: str) -> None:
        self.mode = mode
        self.run_index = run_index
        self.run_id = run_id
        self.calls: list[CallRecord] = []

    def record(
        self,
        *,
        agent: str,
        operation: str,
        messages: list[Any],
        response_text: str,
        latency_ms: float,
        provider_usage: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        estimated_input = count_messages_tokens(messages)
        estimated_output = count_text_tokens(response_text)
        provider_usage = provider_usage or {}
        input_tokens = int(provider_usage.get("input_tokens") or 0)
        output_tokens = int(provider_usage.get("output_tokens") or 0)
        source = "provider" if input_tokens or output_tokens else "tiktoken-estimate"
        if not input_tokens:
            input_tokens = estimated_input
        if not output_tokens:
            output_tokens = estimated_output
        self.calls.append(
            CallRecord(
                run_id=self.run_id,
                mode=self.mode,
                run_index=self.run_index,
                agent=agent,
                operation=operation,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
                estimated_input_tokens=estimated_input,
                estimated_output_tokens=estimated_output,
                usage_source=source,
                latency_ms=latency_ms,
                error=error,
            )
        )


_ENCODING = tiktoken.get_encoding("o200k_base")


def count_text_tokens(text: str) -> int:
    return len(_ENCODING.encode(text or ""))


def _message_text(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(part.get("text", "")) if isinstance(part, dict) else str(part)
            for part in content
        )
    return str(content)


def count_messages_tokens(messages: list[Any]) -> int:
    # Approximation of chat-message framing. Input-side differences are dominated
    # by the context body; using one consistent tokenizer keeps modes comparable.
    return sum(count_text_tokens(_message_text(message)) + 4 for message in messages)


def _usage_metadata(response: Any) -> dict[str, Any]:
    usage = getattr(response, "usage_metadata", None) or {}
    return dict(usage) if isinstance(usage, dict) else {}


def _usage_dict(input_tokens: int, output_tokens: int) -> dict[str, int]:
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
    }


def _contains_all(text: str, groups: tuple[tuple[str, ...], ...]) -> bool:
    lower = text.lower()
    return all(any(term in lower for term in group) for group in groups)


def present_memory_facts(text: str) -> set[str]:
    return {
        key
        for key, alternatives in FACT_PATTERN_ALTERNATIVES.items()
        if any(_contains_all(text, groups) for groups in alternatives)
    }


def _offline_coach_analysis(prompt: str) -> dict[str, Any]:
    facts = present_memory_facts(prompt)
    blind_spots = [
        "$185k is above the current posted band, so the scope case has to carry the ask."
    ]
    moves = ["Open with expanded scope and impact before naming the number."]
    objections = ["$185k requires a stronger business case than tenure or loyalty."]
    if "march_metrics" in facts:
        blind_spots.insert(
            0,
            "The missing March team-health metrics weaken the reliability case before Dana spends political capital.",
        )
        moves.insert(
            1,
            "Close the March team-health metrics loop in one sentence and hand over the proof today.",
        )
        objections.append(
            "What happened to the March team-health metrics promised after the prior review?"
        )
    if "rubric_friday" in facts:
        moves.append(
            "Use Dana's Friday leveling-rubric commitment to make the band discussion concrete."
        )
    if "title_cash" in facts:
        objections.append(
            "Dana can move faster on the senior title than cash and may offer title now as a way to defer cash again."
        )
    if "vp_signoff" in facts:
        moves.append(
            "Ask what exact VP sign-off criteria and date would put the above-band increase in writing."
        )

    analysis_text = "\n".join([*blind_spots, *moves, *objections])
    perspective_text = (
        "The scope case is necessary but not sufficient. " + analysis_text
        if facts
        else "The above-band request is exposed because the preparation does not yet answer the reliability and band questions."
    )
    return {
        "blind_spots": blind_spots[:4],
        "concrete_moves": moves[:5],
        "likely_objections": objections[:4],
        "opening_strategy": (
            "Open with the expanded scope, close the March metrics loop, then use the leveling rubric "
            "to frame $185k as the band for the role actually being performed."
            if {"march_metrics", "rubric_friday"} <= facts
            else "Open with the expanded scope case and make the above-band business case before naming the number."
        ),
        "if_then": [
            {
                "trigger": "She says cash cannot move this cycle.",
                "response": "What exact date, milestone, and VP sign-off criterion can we put in writing today?",
            },
            {
                "trigger": "She offers title instead of cash.",
                "response": "I welcome the title move; before separating it from cash, what band applies to that senior scope?",
            },
        ],
        "perspectives": [
            {"name": "skeptic", "analysis": perspective_text},
            {"name": "counterpart", "analysis": perspective_text},
            {"name": "negotiator", "analysis": perspective_text},
        ],
        "disagreements": [
            "The skeptic treats band policy as the blocker; the negotiator treats reliability repair as the opening."
        ],
        "consensus": ["Lead with scope and impact, not tenure or loyalty."],
    }


def _offline_text(messages: list[Any]) -> str:
    system = _message_text(messages[0]) if messages else ""
    prompt = "\n".join(_message_text(message) for message in messages)
    lower_system = system.lower()
    facts = present_memory_facts(prompt)

    if "hostile analyst" in lower_system:
        rows = [
            "The above-band number is exposed if the case sounds like tenure or loyalty."
        ]
        if "march_metrics" in facts:
            rows.insert(
                0,
                "The missing March team-health metrics are the cleanest reason to doubt reliability.",
            )
        if "vp_signoff" in facts:
            rows.append(
                "VP sign-off is a hard gate, so a vague next-cycle answer is not a win."
            )
        return " ".join(rows)
    if "negotiation coach trained" in lower_system:
        rows = [
            "Do not corner Dana with the number before she agrees the role has expanded."
        ]
        if "title_cash" in facts:
            rows.append(
                "Dana can move faster on title than cash; treat that path as leverage, not as a concession to accept too early."
            )
        if "rubric_friday" in facts:
            rows.append(
                "Ask how Friday's leveling rubric changes the band for the scope already being performed."
            )
        return " ".join(rows)
    if "you have heard this person's preparation" in lower_system:
        rows = [
            "I need a scope-and-impact case I can defend, not two years of frustration."
        ]
        if "march_metrics" in facts:
            rows.append(
                "I also have not forgotten that the March team-health metrics never arrived."
            )
        if "vp_signoff" in facts:
            rows.append(
                "If you want above-band movement, tell me exactly what I can take to VP sign-off."
            )
        return " ".join(rows)
    if "live conversation wingman" in lower_system:
        rows = [
            "Ask what exact date, milestone, and VP sign-off criterion can be put in writing today."
        ]
        if "title_cash" in facts:
            rows.append(
                "Because Dana can move faster on title than cash, test title movement without giving up the cash review."
            )
        if "rubric_friday" in facts:
            rows.append(
                "Tie the number to Friday's leveling rubric rather than negotiating in the abstract."
            )
        return " ".join(rows[:3])
    if "you are dana whitfield" in lower_system:
        if "march_metrics" in facts:
            return "Dana: Before we discuss the number, what happened to the March team-health metrics you owed me?"
        if "vp_signoff" in facts:
            return "Dana: If this is above band, what exactly am I supposed to take to VP sign-off?"
        return "Dana: The scope argument helps, but I still need the business case for moving above band."
    if "post-conversation analyst" in lower_system:
        return "\n".join(
            [
                'You committed: "I will send the updated scope and impact summary within 24 hours."',
                'Dana Whitfield committed: "I will send the skip-level feedback summary by Tuesday so you have the team context in writing."',
                "Potentially unaddressed: the exact VP sign-off criteria and date for any above-band increase.",
                "Send the scope summary and March team-health metrics together so reliability is repaired before the rubric arrives.",
            ]
        )
    return "Acknowledge the constraint, answer with the most specific evidence available, and ask for a dated written next step."


def infer_operation(messages: list[Any]) -> str:
    system = _message_text(messages[0]).lower() if messages else ""
    if "hostile analyst" in system:
        return "coach_perspective_skeptic"
    if "you have heard this person's preparation" in system:
        return "coach_perspective_counterpart"
    if "negotiation coach trained" in system:
        return "coach_perspective_negotiator"
    if "chief of staff" in system:
        return "coach_synthesis"
    if "live conversation wingman" in system:
        return "wingman_answer"
    if "post-conversation analyst" in system:
        return "debrief_synthesis"
    if "you are dana whitfield" in system:
        return "opponent_turn"
    return "llm_call"


class MeteredStructuredModel:
    def __init__(self, parent: "MeteredLLM", schema: Any, include_raw: bool) -> None:
        self.parent = parent
        self.schema = schema
        self.include_raw = include_raw
        self.structured = (
            parent.provider.with_structured_output(schema, include_raw=include_raw)
            if parent.provider is not None
            else None
        )

    def invoke(self, messages: list[Any]) -> Any:
        start = time.perf_counter()
        error = None
        try:
            if self.structured is not None:
                result = self.structured.invoke(messages)
            else:
                parsed = _offline_coach_analysis(
                    "\n".join(_message_text(m) for m in messages)
                )
                input_tokens = count_messages_tokens(messages)
                output_text = json.dumps(parsed, sort_keys=True)
                output_tokens = count_text_tokens(output_text)
                raw = AIMessage(
                    content=output_text,
                    usage_metadata=_usage_dict(input_tokens, output_tokens),
                )
                result = {"parsed": parsed, "raw": raw} if self.include_raw else parsed
        except Exception as exc:
            error = type(exc).__name__
            raise
        finally:
            latency_ms = (time.perf_counter() - start) * 1000
            # The raw usage is not yet knowable when the provider raises; record
            # the metered prompt either way so failed attempts remain visible.
            raw = None
            parsed = None
            try:
                raw = (
                    result.get("raw")
                    if isinstance(result, dict)
                    else getattr(result, "raw", None)
                )
                parsed = result.get("parsed") if isinstance(result, dict) else result
            except Exception:
                pass
            usage = _usage_metadata(raw)
            response_text = (
                json.dumps(parsed, sort_keys=True, default=str)
                if parsed is not None
                else ""
            )
            self.parent.recorder.record(
                agent=self.parent.agent,
                operation="coach_synthesis",
                messages=messages,
                response_text=response_text,
                latency_ms=latency_ms,
                provider_usage=usage,
                error=error,
            )
        return result


class MeteredLLM:
    """Small duck-typed stand-in for ChatOpenAI used by Mettle's graph nodes."""

    def __init__(
        self,
        *,
        agent: str,
        recorder: UsageRecorder,
        provider: Any = None,
        offline: bool = True,
    ) -> None:
        self.agent = agent
        self.recorder = recorder
        self.provider = provider
        self.offline = offline

    def _meter_one(
        self,
        messages: list[Any],
        response: Any,
        latency_ms: float,
        error: str | None = None,
    ) -> Any:
        text = str(getattr(response, "content", "") or "")
        self.recorder.record(
            agent=self.agent,
            operation=infer_operation(messages),
            messages=messages,
            response_text=text,
            latency_ms=latency_ms,
            provider_usage=_usage_metadata(response),
            error=error,
        )
        return response

    def invoke(self, messages: list[Any]) -> Any:
        start = time.perf_counter()
        if self.provider is not None:
            try:
                response = self.provider.invoke(messages)
            except Exception as exc:
                latency_ms = (time.perf_counter() - start) * 1000
                empty = AIMessage(
                    content="",
                    usage_metadata=_usage_dict(count_messages_tokens(messages), 0),
                )
                self._meter_one(messages, empty, latency_ms, error=type(exc).__name__)
                raise
        else:
            input_tokens = count_messages_tokens(messages)
            content = _offline_text(messages)
            output_tokens = count_text_tokens(content)
            response = AIMessage(
                content=content,
                usage_metadata=_usage_dict(input_tokens, output_tokens),
            )
        latency_ms = (time.perf_counter() - start) * 1000
        return self._meter_one(messages, response, latency_ms)

    def batch(self, message_sets: list[list[Any]]) -> list[Any]:
        if self.provider is not None:
            start = time.perf_counter()
            try:
                responses = self.provider.batch(message_sets)
            except Exception as exc:
                latency_ms = (time.perf_counter() - start) * 1000
                for messages in message_sets:
                    empty = AIMessage(
                        content="",
                        usage_metadata=_usage_dict(count_messages_tokens(messages), 0),
                    )
                    self._meter_one(
                        messages,
                        empty,
                        latency_ms / max(len(message_sets), 1),
                        error=type(exc).__name__,
                    )
                raise
            latency_ms = (time.perf_counter() - start) * 1000
            share = latency_ms / max(len(message_sets), 1)
            return [
                self._meter_one(messages, response, share)
                for messages, response in zip(message_sets, responses, strict=False)
            ]
        return [self.invoke(messages) for messages in message_sets]

    def with_structured_output(
        self, schema: Any, include_raw: bool = False
    ) -> MeteredStructuredModel:
        return MeteredStructuredModel(self, schema, include_raw)


def _fact(text: str, kind: str = "fact") -> dict[str, Any]:
    return {
        "text": text,
        "kind": kind,
        "metadata": {"benchmark": "contextcon-full-vs-selective"},
    }


def build_corpus(scale: int = 1) -> Corpus:
    memory_facts = [
        _fact(
            'Dana Whitfield committed in a prior review: I will send the leveling rubric by Friday and we can use it to ground the scope discussion. Evidence quote: "I will send the leveling rubric by Friday and we can use it to ground the scope discussion."',
            "commitment",
        ),
        _fact(
            'You committed in a prior review with Dana Whitfield: I will send the updated scope and impact summary within 24 hours. Evidence quote: "I will send the updated scope and impact summary within 24 hours."',
            "commitment",
        ),
        _fact(
            "Debrief lesson in this conversation with Dana Whitfield: the March team-health metrics were promised but never delivered; repair that reliability gap before asking Dana to spend political capital.",
            "debrief_lesson",
        ),
        _fact(
            "Debrief lesson in this conversation with Dana Whitfield: Dana can move faster on the senior title than on cash this cycle, so title movement must not be traded away without a dated cash review.",
            "debrief_lesson",
        ),
        _fact(
            "Counterpart preference: Dana responds to scope, impact, operational proof, and specific sign-off criteria; tenure and loyalty arguments make her defensive.",
            "counterpart_preference",
        ),
        _fact(
            "Process constraint: anything above the posted band requires VP sign-off, and the compensation cycle closes this quarter.",
            "constraint",
        ),
    ]

    session_templates = [
        (
            "March compensation review",
            "The user described taking ownership of the AI platform launch and two teams. Dana asked for proof that team health had not degraded while scope expanded. The user promised the March team-health metrics but did not send them. Dana said she could not advocate above band without a clean operational story.",
        ),
        (
            "April scope calibration",
            "Dana pushed back on tenure-based framing. She said the useful case was the revenue recovery plan, the number of teams, launch risk, and measurable business impact. She preferred one page of evidence over a long narrative.",
        ),
        (
            "May title discussion",
            "Dana signaled the senior title was easier to move than cash. The user almost accepted title alone, then correctly asked what band would apply to the senior scope. No dated cash review was written down.",
        ),
        (
            "June rubric follow-up",
            "Dana offered to send the leveling rubric by Friday so both sides could discuss the same ladder. She cautioned that the rubric would not itself authorize an above-band increase; VP sign-off was still required.",
        ),
        (
            "August reset after reorg",
            "The user's scope expanded again after the reorg. Dana asked whether the revenue recovery plan was truly owned by the user or merely adjacent to the user. The useful answer named decision rights, launch accountability, and the exact metrics improved.",
        ),
        (
            "October pre-cycle preparation",
            "Dana warned that compensation cases needed to be ready before the cycle closes. She responds better to a precise proposal with a date and sign-off path than to a broad complaint about two deferred cycles.",
        ),
    ]

    turns: list[dict[str, str]] = []
    memory_text: list[str] = [
        "# Full prior-context corpus replayed in baseline mode",
        "",
        "## Durable memory facts",
        *[f"- {item['text']}" for item in memory_facts],
        "",
        "## Negotiation playbook supplied to every agent in the baseline",
        PLAYBOOK_TEXT,
        "",
        "## Prior meetings and cross-agent artifacts",
    ]
    detail_fillers = [
        "Coach advised separating verifiable evidence from inference and preserving disagreement instead of flattening it.",
        "The opponent simulation pressed the weakest operational point rather than offering a friendly response.",
        "Wingman guidance emphasized a short question the user could say out loud in the room.",
        "Debrief converted only quote-backed commitments into durable memory and left advice out of the commitment store.",
    ]
    for repetition in range(max(scale, 1)):
        for session_index, (title, summary) in enumerate(session_templates, start=1):
            session_id = repetition * len(session_templates) + session_index
            memory_text.extend(["", f"### Session {session_id}: {title}", summary])
            for detail_index in range(8):
                detail = detail_fillers[
                    (session_index + detail_index) % len(detail_fillers)
                ]
                line = (
                    f"Turn {detail_index + 1}: {summary} {detail} "
                    f"The discussion covered decision rights, operational evidence, timing, and what could be repeated verbatim in the next meeting. "
                    f"Session {session_id} artifact note {detail_index + 1}: the useful unit was a specific commitment, objection, or proof point rather than a broad transcript replay."
                )
                memory_text.append(line)
                if detail_index in {1, 5}:
                    turns.append(
                        {
                            "role": ("coach", "opponent", "wingman", "debrief")[
                                detail_index % 4
                            ],
                            "input": f"{title}: prepare for the next compensation conversation.",
                            "output": line,
                            "reasoning": "A prior commitment or objection changed the recommendation.",
                        }
                    )

    noise_facts = []
    noise_people = [
        (
            "Priya Raman",
            "a family-office investor who cares about access and consistency",
        ),
        ("Hiro Tanaka", "an insurance allocator who wants process answers in order"),
        ("Sarah Martinez", "a people leader who cares about internal equity"),
        ("Victoria Sterling", "a board director who cares about cash runway"),
    ]
    for index in range(16):
        person, description = noise_people[index % len(noise_people)]
        noise = (
            f"Unrelated memory {index + 1}: {person}, {description}, discussed logistics, portfolio reporting, "
            "travel timing, diligence artifacts, and follow-up owners unrelated to Dana Whitfield's compensation review."
        )
        noise_facts.append(noise)
    memory_text.extend(
        ["", "## Unrelated memory noise", *[f"- {row}" for row in noise_facts]]
    )

    full_text = "\n".join(memory_text)
    return Corpus(
        scale=scale,
        memory_facts=memory_facts,
        conversation_turns=turns,
        noise_facts=noise_facts,
        full_text=full_text,
        token_estimate=count_text_tokens(full_text),
    )


def benchmark_state(owner: str) -> dict[str, Any]:
    return {
        "client_id": owner,
        "scenario_id": "benchmark_salary_review",
        "stakes": BASE_STAKES,
        "counterpart_profile": dict(BASE_PROFILE),
        "user_weak_points": [
            "May accept a vague next-cycle promise instead of a dated commitment.",
            "May over-justify with loyalty and effort rather than scope and impact.",
        ],
        "transcript": [],
        "nudges_sent": [],
        "phase": "prep",
    }


def full_replay_snapshot(query: str, corpus: Corpus) -> dict[str, Any]:
    return {
        "status": "ready",
        "query": query,
        "memories": [
            {
                "kind": "memory",
                "id": "baseline-full-context-replay",
                "text": corpus.full_text,
            }
        ],
        "knowledge": [],
        "conversation_hits": [],
        "captured_at": "benchmark",
    }


def local_selective_snapshot(
    query: str, corpus: Corpus, limit: int = 6
) -> dict[str, Any]:
    # Offline smoke mode approximates Meko's bounded retrieval by selecting the
    # critical memory facts and a compact playbook excerpt. Live mode does not use
    # this path; it calls context_search in Meko Cloud.
    rows = [
        {
            "kind": "memory",
            "id": f"offline-memory-{index}",
            "text": item["text"],
        }
        for index, item in enumerate(corpus.memory_facts[:limit], start=1)
    ]
    return {
        "status": "ready",
        "query": query,
        "memories": rows,
        "knowledge": [
            {
                "kind": "knowledge_base",
                "id": "offline-playbook-excerpt",
                "text": PLAYBOOK_TEXT[:1400],
            }
        ],
        "conversation_hits": [],
        "captured_at": "benchmark",
        "token_savings": {
            "tokens_saved": max(
                corpus.token_estimate
                - count_text_tokens("\n".join(row["text"] for row in rows)),
                0,
            )
        },
    }


def flatten_coach(analysis: dict[str, Any] | None) -> str:
    if not analysis:
        return ""
    parts: list[str] = []
    for key in (
        "blind_spots",
        "concrete_moves",
        "likely_objections",
        "disagreements",
        "consensus",
    ):
        value = analysis.get(key) or []
        parts.extend(str(item) for item in value)
    parts.append(str(analysis.get("opening_strategy") or ""))
    for item in analysis.get("if_then") or []:
        parts.append(str(item.get("trigger", "")))
        parts.append(str(item.get("response", "")))
    for perspective in analysis.get("perspectives") or []:
        parts.append(str(perspective.get("analysis", "")))
    return "\n".join(parts)


def fact_score(text: str, expected: set[str]) -> float:
    if not expected:
        return 1.0
    present = present_memory_facts(text)
    return len(present & expected) / len(expected)


def commitment_extraction_score(commitments: list[dict[str, Any]] | None) -> float:
    """Score verified structured commitments rather than exact note phrasing.

    The product contract is quote-backed extraction, not a particular string
    template. A commitment counts only when the verifier attached it to the
    right actor and the verbatim quote carries the frozen transcript fact.
    """
    if commitments is None:
        return 0.0
    user_ok = False
    dana_ok = False
    for item in commitments:
        speaker = str(item.get("speaker") or "").lower()
        evidence = f"{item.get('text') or ''}\n{item.get('quote') or ''}".lower()
        if speaker in {"user", "you"} and all(
            term in evidence for term in ("scope", "impact", "24 hours")
        ):
            user_ok = True
        if "dana" in speaker and all(
            term in evidence for term in ("skip-level", "feedback summary", "tuesday")
        ):
            dana_ok = True
    return (int(user_ok) + int(dana_ok)) / 2


def score_outputs(
    outputs: dict[str, str],
    coach_analysis: dict[str, Any] | None,
    debrief_notes: list[str],
    debrief_commitments: list[dict[str, Any]] | None = None,
) -> dict[str, float]:
    coach_text = flatten_coach(coach_analysis)
    wingman_text = outputs.get("wingman", "")
    opponent_text = outputs.get("opponent", "")
    scores = {
        "coach": fact_score(
            coach_text, {"march_metrics", "rubric_friday", "title_cash", "vp_signoff"}
        ),
        "opponent": fact_score(opponent_text, {"march_metrics"}),
        "wingman": fact_score(wingman_text, {"title_cash", "vp_signoff"}),
    }
    if debrief_commitments is not None:
        scores["debrief"] = commitment_extraction_score(debrief_commitments)
    else:
        debrief_text = "\n".join(debrief_notes)
        exact_user = 'You committed: "I will send the updated scope and impact summary within 24 hours."'
        exact_dana = 'Dana Whitfield committed: "I will send the skip-level feedback summary by Tuesday so you have the team context in writing."'
        scores["debrief"] = (
            int(exact_user in debrief_text) + int(exact_dana in debrief_text)
        ) / 2
    return scores


def memory_hits_from_snapshot(snapshot: dict[str, Any] | None) -> float:
    if not snapshot or snapshot.get("status") != "ready":
        return 0.0
    text = "\n".join(
        str(item.get("text") or "")
        for key in ("memories", "knowledge", "conversation_hits")
        for item in (snapshot.get(key) or [])
    )
    return len(present_memory_facts(text)) / len(FACT_PATTERNS)


def create_provider(max_tokens: int | None = None) -> Any:
    from graph.llm import get_llm

    return get_llm(max_tokens=max_tokens)


def llm_factory(agent: str, recorder: UsageRecorder, use_live_llm: bool):
    def factory(max_tokens: int | None = None) -> MeteredLLM:
        provider = create_provider(max_tokens=max_tokens) if use_live_llm else None
        return MeteredLLM(
            agent=agent, recorder=recorder, provider=provider, offline=provider is None
        )

    return factory


def seed_datapack(
    datapack_id: str, corpus: Corpus, owner: str, *, seed_conversations: bool = True
) -> dict[str, Any]:
    os.environ["MEKO_DATAPACK_ID"] = datapack_id
    state = benchmark_state(owner)
    written = meko.remember_facts("debrief", state, corpus.memory_facts, dedupe=True)
    noise_people = [
        ("Priya Raman", "Castell Family Office"),
        ("Hiro Tanaka", "Aster Insurance"),
        ("Sarah Martinez", "Meridian Labs"),
        ("Victoria Sterling", "Northstar Board"),
    ]
    grouped_noise: dict[int, list[dict[str, Any]]] = {}
    for index, text in enumerate(corpus.noise_facts):
        grouped_noise.setdefault(index % len(noise_people), []).append(
            {"text": text, "kind": "noise", "metadata": {"benchmark": "noise"}}
        )
    noise_write_count = 0
    for index, facts in grouped_noise.items():
        name, organization = noise_people[index]
        noise_state = {
            **state,
            "scenario_id": "benchmark_noise",
            "counterpart_profile": {"name": name, "organization": organization},
        }
        noise_rows = meko.remember_facts("debrief", noise_state, facts, dedupe=True)
        noise_write_count += len([row for row in noise_rows if not row.get("existing")])
    if seed_conversations:
        for index, turn in enumerate(corpus.conversation_turns[:12]):
            meko.record_turn(
                turn["role"],
                state,
                input_text=turn["input"],
                output_text=turn["output"],
                reasoning=turn["reasoning"],
                plan=["Recall prior context.", "Produce bounded guidance."],
                metadata={"benchmark": "seed"},
                seed_suffix=f"benchmark-seed-{owner}-{index}",
            )
    return {
        "datapack_id": datapack_id,
        "memory_write_count": len([row for row in written if not row.get("existing")])
        + noise_write_count,
        "counterpart_memory_write_count": len(
            [row for row in written if not row.get("existing")]
        ),
        "noise_write_count": noise_write_count,
        "memory_fixture_count": len(written)
        + sum(len(facts) for facts in grouped_noise.values()),
        "conversation_seed_count": min(len(corpus.conversation_turns), 12)
        if seed_conversations
        else 0,
    }


def create_datapack(name_prefix: str) -> str:
    name = f"{name_prefix}-{uuid.uuid4().hex[:10]}"[:80]
    with MekoClient() as client:
        result = client.call(
            "datapack_create", {"conversation_id": uuid.uuid4().hex, "name": name}
        )
    datapack_id = (
        result.get("datapack_id") or result.get("id")
        if isinstance(result, dict)
        else None
    )
    if not datapack_id:
        raise RuntimeError(f"datapack_create returned no id: {result}")
    return str(datapack_id)


def seed_knowledge(datapack_id: str, owner: str) -> dict[str, Any]:
    from scripts.seed_meko_knowledge import upload_file, wait_for_index

    state = benchmark_state(owner)
    with MekoClient() as client:
        conversation_id = meko.ensure_conversation(client, state, "coach", datapack_id)
        path = (
            Path(__file__).resolve().parents[1]
            / "knowledge"
            / "negotiation-playbook.md"
        )
        uploaded = upload_file(client, datapack_id, conversation_id, path)
        return wait_for_index(client, datapack_id, conversation_id, uploaded)


def run_episode(
    *,
    mode: str,
    run_index: int,
    corpus: Corpus,
    owner: str,
    use_live_llm: bool,
    live_meko: bool,
    input_cost_per_million: float,
    output_cost_per_million: float,
) -> EpisodeResult:
    run_id = uuid.uuid4().hex[:12]
    recorder = UsageRecorder(mode, run_index, run_id)
    result = EpisodeResult(mode=mode, run_index=run_index, run_id=run_id)
    state = benchmark_state(owner)
    started = time.perf_counter()

    def baseline_recall(
        query: str, recall_state: dict[str, Any], *, role: str, limit: int = 6
    ):
        return full_replay_snapshot(query, corpus)

    def offline_selective_recall(
        query: str, recall_state: dict[str, Any], *, role: str, limit: int = 6
    ):
        return local_selective_snapshot(query, corpus, limit=limit)

    patches = [
        patch.object(
            coach_mod, "get_llm", llm_factory("coach", recorder, use_live_llm)
        ),
        patch.object(
            opponent_mod, "get_llm", llm_factory("opponent", recorder, use_live_llm)
        ),
        patch.object(
            wingman_mod, "get_llm", llm_factory("wingman", recorder, use_live_llm)
        ),
        patch.object(
            debrief_mod, "get_llm", llm_factory("debrief", recorder, use_live_llm)
        ),
    ]
    meko_post_events: list[dict[str, Any]] = []
    if live_meko and mode == "meko":
        original_post = meko.MekoClient._post

        def timed_post(client, payload):
            params = payload.get("params") if isinstance(payload, dict) else {}
            operation = (
                params.get("name")
                if isinstance(params, dict) and params.get("name")
                else payload.get("method", "unknown")
            )
            start = time.perf_counter()
            error = None
            try:
                return original_post(client, payload)
            except Exception as exc:
                error = type(exc).__name__
                raise
            finally:
                meko_post_events.append(
                    {
                        "operation": operation,
                        "latency_ms": (time.perf_counter() - start) * 1000,
                        "error": error,
                    }
                )

        patches.append(patch.object(meko.MekoClient, "_post", timed_post))
    if mode == "baseline":
        patches.extend(
            [
                patch.object(meko, "recall", baseline_recall),
                patch.object(meko, "enabled", lambda: False),
                patch.object(meko, "put_artifact", lambda *args, **kwargs: None),
                patch.object(meko, "record_turn", lambda *args, **kwargs: None),
                patch.object(meko, "remember_facts", lambda *args, **kwargs: []),
                patch.object(meko, "track_token_usage", lambda *args, **kwargs: False),
                patch.object(meko, "build_audit_report", lambda *args, **kwargs: None),
            ]
        )
    elif not live_meko:
        patches.extend(
            [
                patch.object(meko, "recall", offline_selective_recall),
                patch.object(meko, "enabled", lambda: False),
                patch.object(meko, "put_artifact", lambda *args, **kwargs: None),
                patch.object(meko, "record_turn", lambda *args, **kwargs: None),
                patch.object(meko, "remember_facts", lambda *args, **kwargs: []),
                patch.object(meko, "track_token_usage", lambda *args, **kwargs: False),
                patch.object(meko, "build_audit_report", lambda *args, **kwargs: None),
            ]
        )
    else:
        patches.append(patch.object(meko, "remember_facts", lambda *args, **kwargs: []))

    outputs: dict[str, str] = {}
    coach_analysis = None
    debrief_notes: list[str] = []
    debrief_commitments: list[dict[str, Any]] = []
    memory_hit_rates: dict[str, float] = {}
    try:
        with contextlib.ExitStack() as stack:
            for patcher in patches:
                stack.enter_context(patcher)
            coach_update = coach_mod.run_coach(dict(state))
            coach_analysis = coach_update.get("coach_analysis")
            memory_hit_rates["coach"] = memory_hits_from_snapshot(
                coach_update.get("meko_snapshot")
            )
            state.update(
                {
                    "coach_analysis": coach_analysis,
                    "meko_snapshot": coach_update.get("meko_snapshot"),
                    "meko_events": coach_update.get("meko_events") or [],
                }
            )

            opponent_state = {
                **state,
                "phase": "rehearsal",
                "transcript": [USER_OPENING_TURN],
            }
            opponent_update = opponent_mod.run_opponent(opponent_state)
            opponent_transcript = opponent_update.get("transcript") or []
            outputs["opponent"] = (
                str(opponent_transcript[-1].get("text", ""))
                if opponent_transcript
                else ""
            )
            memory_hit_rates["opponent"] = memory_hits_from_snapshot(
                opponent_update.get("meko_snapshot")
            )

            wingman_state = {
                **state,
                "transcript": FIXED_LIVE_TRANSCRIPT,
                "open_reactive_query": WINGMAN_QUERY,
            }
            wingman_update = wingman_mod.answer_reactive_query(wingman_state)
            outputs["wingman"] = str(wingman_update.get("reactive_reply") or "")
            memory_hit_rates["wingman"] = memory_hits_from_snapshot(
                wingman_update.get("meko_snapshot")
            )

            debrief_state = {
                **state,
                "phase": "debrief",
                "transcript": FIXED_LIVE_TRANSCRIPT,
                "conversation_source": "rehearsal",
            }
            debrief_update = debrief_mod.run_debrief(debrief_state)
            debrief_notes = list(debrief_update.get("debrief_notes") or [])
            debrief_commitments = list(debrief_update.get("debrief_commitments") or [])
            outputs["coach"] = flatten_coach(coach_analysis)
            outputs["debrief"] = "\n".join(debrief_notes)
    except Exception as exc:
        result.warnings.append(f"episode error: {type(exc).__name__}: {exc}")

    result.wall_latency_ms = (time.perf_counter() - started) * 1000
    result.calls = recorder.calls
    result.outputs = outputs
    result.input_tokens = sum(call.input_tokens for call in recorder.calls)
    result.output_tokens = sum(call.output_tokens for call in recorder.calls)
    result.total_tokens = result.input_tokens + result.output_tokens
    result.model_latency_ms = sum(call.latency_ms for call in recorder.calls)
    result.cost_usd = (
        result.input_tokens * input_cost_per_million / 1_000_000
        + result.output_tokens * output_cost_per_million / 1_000_000
    )
    result.quality = score_outputs(
        outputs, coach_analysis, debrief_notes, debrief_commitments
    )
    result.overall_quality = sum(result.quality.values()) / max(len(result.quality), 1)
    result.memory_hit_rates = memory_hit_rates
    if meko_post_events:
        by_operation: dict[str, dict[str, float]] = {}
        for event in meko_post_events:
            row = by_operation.setdefault(
                str(event["operation"]),
                {"count": 0, "latency_ms": 0.0, "errors": 0},
            )
            row["count"] += 1
            row["latency_ms"] += float(event["latency_ms"])
            row["errors"] += int(bool(event.get("error")))
        result.meko_operations = {
            "count": len(meko_post_events),
            "latency_ms": sum(float(event["latency_ms"]) for event in meko_post_events),
            "errors": sum(int(bool(event.get("error"))) for event in meko_post_events),
            "by_operation": by_operation,
        }
    return result


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(round((len(ordered) - 1) * p), len(ordered) - 1)
    return ordered[index]


def aggregate(results: list[EpisodeResult]) -> dict[str, Any]:
    modes: dict[str, list[EpisodeResult]] = {}
    for result in results:
        modes.setdefault(result.mode, []).append(result)

    summary: dict[str, Any] = {}
    for mode, rows in modes.items():
        agent_tokens: dict[str, list[int]] = {}
        agent_latency: dict[str, list[float]] = {}
        quality_keys = sorted({key for row in rows for key in row.quality})
        for row in rows:
            tokens_this_run: dict[str, int] = {}
            latency_this_run: dict[str, float] = {}
            for call in row.calls:
                tokens_this_run[call.agent] = (
                    tokens_this_run.get(call.agent, 0) + call.total_tokens
                )
                latency_this_run[call.agent] = (
                    latency_this_run.get(call.agent, 0.0) + call.latency_ms
                )
            for agent, tokens in tokens_this_run.items():
                agent_tokens.setdefault(agent, []).append(tokens)
            for agent, latency in latency_this_run.items():
                agent_latency.setdefault(agent, []).append(latency)
        summary[mode] = {
            "runs": len(rows),
            "mean_input_tokens": mean([row.input_tokens for row in rows]),
            "mean_output_tokens": mean([row.output_tokens for row in rows]),
            "mean_total_tokens": mean([row.total_tokens for row in rows]),
            "median_total_tokens": percentile([row.total_tokens for row in rows], 0.5),
            "p95_total_tokens": percentile([row.total_tokens for row in rows], 0.95),
            "mean_wall_latency_ms": mean([row.wall_latency_ms for row in rows]),
            "mean_model_latency_ms": mean([row.model_latency_ms for row in rows]),
            "mean_cost_usd": mean([row.cost_usd for row in rows]),
            "mean_overall_quality": mean([row.overall_quality for row in rows]),
            "quality_by_agent": {
                key: mean([row.quality.get(key, 0.0) for row in rows])
                for key in quality_keys
            },
            "mean_memory_hit_rate": mean(
                [
                    mean(list(row.memory_hit_rates.values()))
                    for row in rows
                    if row.memory_hit_rates
                ]
            ),
            "mean_meko_operation_count": mean(
                [row.meko_operations.get("count", 0) for row in rows]
            ),
            "mean_meko_operation_latency_ms": mean(
                [row.meko_operations.get("latency_ms", 0.0) for row in rows]
            ),
            "mean_meko_operation_errors": mean(
                [row.meko_operations.get("errors", 0) for row in rows]
            ),
            "tokens_by_agent": {
                agent: mean(values) for agent, values in sorted(agent_tokens.items())
            },
            "model_latency_by_agent_ms": {
                agent: mean(values) for agent, values in sorted(agent_latency.items())
            },
        }

    baseline = summary.get("baseline", {})
    selective = summary.get("meko", {})
    if baseline and selective and selective.get("mean_total_tokens"):
        summary["comparison"] = {
            "token_reduction_factor": baseline["mean_total_tokens"]
            / selective["mean_total_tokens"],
            "input_token_reduction_factor": baseline["mean_input_tokens"]
            / max(selective["mean_input_tokens"], 1),
            "cost_reduction_factor": baseline["mean_cost_usd"]
            / selective["mean_cost_usd"]
            if selective["mean_cost_usd"]
            else None,
            "wall_latency_ratio_baseline_over_meko": baseline["mean_wall_latency_ms"]
            / selective["mean_wall_latency_ms"]
            if selective["mean_wall_latency_ms"]
            else None,
            "model_latency_ratio_baseline_over_meko": baseline["mean_model_latency_ms"]
            / selective["mean_model_latency_ms"]
            if selective["mean_model_latency_ms"]
            else None,
            "quality_delta_meko_minus_baseline": selective["mean_overall_quality"]
            - baseline["mean_overall_quality"],
        }
    return summary


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# ContextCon token benchmark — Mettle",
        "",
        "Comparison: replaying the full longitudinal context to every agent versus selective Meko retrieval through `context_search` / collective memory / knowledge chunks.",
        "",
        f"- Generated: `{report['generated_at']}`",
        f"- Runs per mode: `{report['runs_per_mode']}`",
        f"- Agents per run: `{', '.join(report['agents'])}`",
        f"- Scenario/input set: `{report['input_set']}` (frozen across modes and repetitions)",
        f"- Corpus replay size: `{report['corpus_tokens']}` estimated input tokens before prompt scaffolding",
        f"- LLM mode: `{report['llm_mode']}`",
        f"- Meko mode: `{report['meko_mode']}`",
        f"- Datapack: `{report.get('datapack_id') or 'not-live'}`",
        "",
        "| Mode | Mean total tokens | Mean input | Mean output | Mean cost | Mean model latency | Mean wall latency | Mean quality |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for mode in ("baseline", "meko"):
        row = summary.get(mode)
        if not row:
            continue
        lines.append(
            f"| {mode} | {row['mean_total_tokens']:.0f} | {row['mean_input_tokens']:.0f} | {row['mean_output_tokens']:.0f} | ${row['mean_cost_usd']:.5f} | {row['mean_model_latency_ms']:.0f} ms | {row['mean_wall_latency_ms']:.0f} ms | {row['mean_overall_quality']:.2f} |"
        )
    comparison = summary.get("comparison") or {}
    if comparison:
        lines.extend(
            [
                "",
                "## Headline",
                "",
                f"- Token reduction factor: **{comparison['token_reduction_factor']:.2f}x**",
                f"- Input-token reduction factor: **{comparison['input_token_reduction_factor']:.2f}x**",
                f"- Quality delta (Meko minus baseline): **{comparison['quality_delta_meko_minus_baseline']:+.2f}** on a 0–1 deterministic rubric",
                f"- Cost reduction factor: **{(comparison.get('cost_reduction_factor') or 0):.2f}x**"
                if comparison.get("cost_reduction_factor")
                else "- Cost reduction factor: not computable when offline cost is zero",
                f"- Model-latency ratio (baseline / Meko): **{(comparison.get('model_latency_ratio_baseline_over_meko') or 0):.2f}x**"
                if comparison.get("model_latency_ratio_baseline_over_meko")
                else "- Model-latency ratio: unavailable",
            ]
        )
    meko_summary = summary.get("meko", {})
    if meko_summary.get("mean_meko_operation_count"):
        lines.extend(
            [
                "",
                "## Meko operation overhead",
                "",
                f"- Mean MCP HTTP operations per Meko run: **{meko_summary.get('mean_meko_operation_count', 0):.1f}**",
                f"- Mean time inside those operations: **{meko_summary.get('mean_meko_operation_latency_ms', 0) / 1000:.2f}s**",
                f"- Mean transport/operation errors per run: **{meko_summary.get('mean_meko_operation_errors', 0):.1f}**",
            ]
        )
    lines.extend(
        [
            "",
            "## Tokens per agent",
            "",
            "| Agent | Baseline mean tokens | Meko mean tokens |",
            "|---|---:|---:|",
        ]
    )
    agents = sorted(
        set((summary.get("baseline", {}).get("tokens_by_agent") or {}))
        | set((summary.get("meko", {}).get("tokens_by_agent") or {}))
    )
    for agent in agents:
        base = summary.get("baseline", {}).get("tokens_by_agent", {}).get(agent, 0.0)
        selective = summary.get("meko", {}).get("tokens_by_agent", {}).get(agent, 0.0)
        lines.append(f"| {agent} | {base:.0f} | {selective:.0f} |")
    lines.extend(
        [
            "",
            "## Methodology",
            "",
            "- The baseline receives the entire frozen longitudinal corpus in each agent prompt — the conventional full-context handoff.",
            "- The Meko run receives only bounded `context_search` results: relevant memories, knowledge chunks, and prior conversation hits.",
            "- The seeded memory fixture is frozen across repeated measurement runs. This is deliberate: repeating one identical input while writing each output back would test near-duplicate memory accumulation, not the token cost of equivalent context access. The write-back path is exercised in seeding and the product demo; turns, artifacts, token tracking, and audit writes remain live here.",
            "- Coach runs three adversarial perspectives plus one synthesis; Opponent, Wingman, and Debrief each run one task. Tokens are summed across all model invocations in the run.",
            "- Provider usage metadata is used when available. Otherwise `o200k_base` tokenization is a consistent estimator and is labeled as such in the JSON call records.",
            "- Quality is a transparent deterministic rubric over facts deliberately removed from the base scenario and present only in prior context. It accepts evidence-shaped paraphrases (for example, title-now plus dated-cash sequencing) rather than requiring exact source strings, and Debrief is scored on verified structured commitments. It is a regression check for context loss, not a claim of absolute model quality.",
            "- Wall latency includes Meko retrieval/write overhead in the Meko mode. Model latency isolates generation calls; both are reported because sync memory writes are architectural overhead.",
        ]
    )
    if report["llm_mode"] != "live":
        lines.extend(
            [
                "",
                "**Evidence limitation:** this report used deterministic offline completions, so latency and output quality are harness smoke-test values rather than final challenge evidence. Re-run with a funded/working OpenAI-compatible provider before submission.",
            ]
        )
    return "\n".join(lines) + "\n"


def _results_json(results: list[EpisodeResult]) -> list[dict[str, Any]]:
    rows = []
    for result in results:
        row = asdict(result)
        row["calls"] = [asdict(call) for call in result.calls]
        rows.append(row)
    return rows


def probe_live_llm() -> tuple[bool, str]:
    try:
        provider = create_provider(max_tokens=128)
        if provider is None:
            return False, "OPENAI_API_KEY not configured"
        response = provider.invoke("Reply with exactly: ready")
        if str(getattr(response, "content", "")).strip():
            return True, "probe succeeded"
        return False, "probe returned empty content"
    except Exception as exc:
        return False, f"probe failed: {type(exc).__name__}: {str(exc)[:180]}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument(
        "--scale", type=int, default=1, help="multiplier for prior-context corpus size"
    )
    parser.add_argument("--owner", default="c_contextcon_benchmark")
    parser.add_argument(
        "--datapack-id",
        default="",
        help="reuse an existing synthetic benchmark datapack",
    )
    parser.add_argument(
        "--skip-seed",
        action="store_true",
        help="assume --datapack-id is already seeded",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="smoke-test without live Meko or a live LLM",
    )
    parser.add_argument(
        "--llm", choices=("auto", "offline", "required"), default="auto"
    )
    parser.add_argument("--input-cost-per-million", type=float, default=0.10)
    parser.add_argument("--output-cost-per-million", type=float, default=0.60)
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "docs" / "contextcon"))
    args = parser.parse_args()

    if args.runs < 1:
        raise SystemExit("--runs must be positive")
    if args.scale < 1:
        raise SystemExit("--scale must be positive")

    corpus = build_corpus(args.scale)
    live_meko = not args.offline
    use_live_llm = False
    llm_mode = "offline-deterministic"
    if args.llm != "offline":
        ok, detail = probe_live_llm()
        if ok:
            use_live_llm = True
            llm_mode = "live"
        elif args.llm == "required":
            raise SystemExit(f"live LLM required but unavailable: {detail}")
        else:
            llm_mode = f"offline-deterministic ({detail})"

    datapack_id = args.datapack_id
    seed_info: dict[str, Any] = {}
    knowledge_info: dict[str, Any] = {}
    if live_meko:
        if not meko.enabled():
            raise SystemExit(
                "live benchmark requires MEKO_API_KEY / .env.meko.local; use --offline for harness smoke tests"
            )
        datapack_id = datapack_id or create_datapack("mettle-contextcon-benchmark")
        os.environ["MEKO_DATAPACK_ID"] = datapack_id
        if not args.skip_seed:
            seed_info = seed_datapack(datapack_id, corpus, args.owner)
            knowledge_info = seed_knowledge(datapack_id, args.owner)
    else:
        datapack_id = datapack_id or "offline-simulated"

    results: list[EpisodeResult] = []
    for mode in ("baseline", "meko"):
        for run_index in range(1, args.runs + 1):
            result = run_episode(
                mode=mode,
                run_index=run_index,
                corpus=corpus,
                owner=args.owner,
                use_live_llm=use_live_llm,
                live_meko=live_meko,
                input_cost_per_million=args.input_cost_per_million,
                output_cost_per_million=args.output_cost_per_million,
            )
            results.append(result)
            print(
                f"{mode} run {run_index}/{args.runs}: {result.total_tokens} tokens, "
                f"quality {result.overall_quality:.2f}, wall {result.wall_latency_ms:.0f}ms",
                flush=True,
            )

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runs_per_mode": args.runs,
        "agents": ["coach", "opponent", "wingman", "debrief"],
        "input_set": "benchmark_salary_review/frozen-transcript-v2",
        "corpus_tokens": corpus.token_estimate,
        "corpus_scale": args.scale,
        "llm_mode": llm_mode,
        "meko_mode": "live" if live_meko else "offline-simulated",
        "datapack_id": datapack_id,
        "seed": seed_info,
        "knowledge": knowledge_info,
        "pricing": {
            "input_per_million_usd": args.input_cost_per_million,
            "output_per_million_usd": args.output_cost_per_million,
        },
        "summary": aggregate(results),
        "runs": _results_json(results),
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "meko-token-benchmark.json"
    md_path = out_dir / "meko-token-benchmark.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    md_path.write_text(render_markdown(report))
    print(f"wrote {json_path}")
    print(f"wrote {md_path}")
    comparison = report["summary"].get("comparison") or {}
    if comparison:
        print(
            "token reduction factor: "
            f"{comparison['token_reduction_factor']:.2f}x; "
            f"quality delta {comparison['quality_delta_meko_minus_baseline']:+.2f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
