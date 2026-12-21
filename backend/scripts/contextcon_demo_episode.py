"""Run one synthetic cross-agent ContextCon episode through the public backend API."""

from __future__ import annotations

import argparse
import json
from typing import Any

import httpx

COUNTERPART = {
    "name": "Dana Whitfield",
    "organization": "Meridian Labs",
}

CASH_QUESTION = (
    "She says cash cannot move this cycle. What should I ask for instead of conceding?"
)

MATRIX_WINGMAN_QUESTIONS = [
    "She questions whether the team-health operating rhythm is really owned by me. What proof should I offer?",
    "She says the posted band stops at my current level. How do I reopen leveling without sounding abrasive?",
    "She offers a title change with no date for compensation review. Should I accept it?",
    "She asks why this review is different from the March conversation. What should I say?",
    "She wants VP sign-off before any cash movement. What exactly should I ask her to put in writing?",
    "She goes quiet after I name $185k. What should my next sentence be?",
]


def post(
    client: httpx.Client, path: str, body: dict[str, Any], owner: str
) -> dict[str, Any]:
    response = client.post(
        path,
        json=body,
        headers={"x-mettle-client-id": owner},
        timeout=120,
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError(f"{path} returned {type(data).__name__}")
    return data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8123")
    parser.add_argument("--owner", default="c_contextcon_demo")
    parser.add_argument(
        "--single-decision",
        action="store_true",
        help="Run only the canonical four-agent episode, not the ten-decision matrix.",
    )
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    transcript = [
        {
            "speaker": "counterpart",
            "text": "I read your note — $185k is above band for your level. Walk me through the scope case.",
            "timestamp": "2026-12-21T15:00:00Z",
        },
        {
            "speaker": "user",
            "text": "The scope has expanded beyond my level: I own the roadmap, the cross-functional launch, and the team-health operating rhythm.",
            "timestamp": "2026-12-21T15:00:30Z",
        },
    ]

    with httpx.Client(base_url=base) as client:
        coach = post(
            client,
            "/webmcp/coach",
            {"scenario_id": "salary_review", "transcript": transcript},
            args.owner,
        )
        opponent = post(
            client,
            "/webmcp/opponent",
            {
                "scenario_id": "salary_review",
                "transcript": transcript,
                "coach_analysis": coach.get("coach_analysis"),
            },
            args.owner,
        )
        opponent_reply = opponent.get("response") or ""
        live_transcript = [
            *transcript,
            {
                "speaker": "counterpart",
                "text": opponent_reply
                or "I hear the scope case, but cash cannot move this cycle.",
                "timestamp": "2026-12-21T15:01:00Z",
            },
            {
                "speaker": "counterpart",
                "text": "Cash cannot move this cycle.",
                "timestamp": "2026-12-21T15:01:30Z",
            },
        ]
        wingman = post(
            client,
            "/webmcp/wingman",
            {
                "scenario_id": "salary_review",
                "transcript": live_transcript,
                "coach_analysis": coach.get("coach_analysis"),
                "open_reactive_query": CASH_QUESTION,
            },
            args.owner,
        )
        matrix_replies = []
        if not args.single_decision:
            for question in MATRIX_WINGMAN_QUESTIONS:
                matrix_replies.append(
                    post(
                        client,
                        "/webmcp/wingman",
                        {
                            "scenario_id": "salary_review",
                            "transcript": live_transcript,
                            "coach_analysis": coach.get("coach_analysis"),
                            "open_reactive_query": question,
                        },
                        args.owner,
                    )
                )
        debrief_transcript = [
            *live_transcript,
            {
                "speaker": "user",
                "text": wingman.get("reply")
                or "Can we confirm the senior title now and put a dated cash review in writing?",
                "timestamp": "2026-12-21T15:02:00Z",
            },
            {
                "speaker": "user",
                "text": "I will send the updated scope and impact summary within 24 hours.",
                "timestamp": "2026-12-21T15:02:30Z",
            },
            {
                "speaker": "counterpart",
                "text": "I will send the leveling rubric by Friday.",
                "timestamp": "2026-12-21T15:03:00Z",
            },
        ]
        debrief = post(
            client,
            "/webmcp/debrief",
            {"scenario_id": "salary_review", "transcript": debrief_transcript},
            args.owner,
        )
        replay = post(
            client,
            "/meko/replay",
            {
                "scenario_id": "salary_review",
                "counterpart_profile": COUNTERPART,
                "limit": 12,
            },
            args.owner,
        )

    print(
        json.dumps(
            {
                "owner": args.owner,
                "wingman_reply": wingman.get("reply"),
                "matrix_wingman_decisions": len(matrix_replies)
                if "matrix_replies" in locals()
                else 0,
                "debrief_note_count": len(debrief.get("notes") or []),
                "replay": {
                    "status": replay.get("status"),
                    "turn_count": replay.get("turn_count"),
                    "conversation_count": replay.get("conversation_count"),
                    "agents": replay.get("agents"),
                    "latest_turns": [
                        {
                            "agent": turn.get("agent"),
                            "input": turn.get("input"),
                            "output": turn.get("output"),
                            "citation_count": len(turn.get("citation_ids") or []),
                        }
                        for turn in (replay.get("turns") or [])[-4:]
                    ],
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
